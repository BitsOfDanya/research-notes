import hashlib, itertools, json
from run import (
    actions,
    base,
    coder,
    digests,
    grid,
    here,
    instruction,
    main,
    orders,
    query,
    tags,
)
from bench import experiments, make, policy, prefixes
from collections import Counter
import statistics, csv, random
from operator import itemgetter


def old(suffix=""):
    file = here.parent / "pilot" / ("qwen" + suffix + ".jsonl")
    obs = [
        x for x in map(json.loads, file.read_text().splitlines()) if x["mode"] == "full"
    ]
    d = {o["input"]: o["pred"] for o in obs}
    assert len(d) == len(obs) == 72
    return [d[query(r, p)] for r in base for p in prefixes[:2]]


def checked(file, plan, model):
    result = {}
    with (here / (file + ".jsonl")).open() as f:
        for task, line in itertools.zip_longest(plan, f):
            assert task and line, file + " incomplete"
            k, r, p, key, order = task
            rec = json.loads(line)
            assert k not in result and k == rec["id"] and rec["model"] == model
            assert rec["digest"].startswith(digests[model])
            assert rec["done"] == "stop"
            assert rec["pred"] == actions[key.index(rec["raw"])]
            body = dict(
                model=model,
                messages=[
                    dict(role="system", content=instruction(key, order)),
                    dict(role="user", content=query(r, p)),
                ],
                format=dict(type="string", enum=list("ABCD")),
                stream=False,
                options=dict(temperature=0, seed=42, num_predict=8, num_ctx=2048),
            )
            assert (
                rec["hash"]
                == hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            )
            result[k] = rec["pred"]
    return result


def summarize(y, p):
    assert len(y) == len(p) and set(p) <= set(actions)
    n = len(y)
    m = [
        [sum(a == c and b == d for a, b in zip(y, p)) for d in actions] for c in actions
    ]
    tp = sum(m[i][i] for i in range(4))
    macro = statistics.mean(
        2 * m[i][i] / (y.count(c) + p.count(c)) for i, c in enumerate(actions)
    )
    miss = y.count(actions[3]) - m[3][3]
    bad = p.count(actions[2]) - m[2][2]
    sent = p.count(actions[3])
    return dict(
        n=n,
        ok=tp,
        acc=tp / n,
        f1=macro,
        matrix=m,
        miss=miss,
        sent=sent,
        recall=1 - miss / y.count(actions[3]),
        bad=bad,
        wrong_action_for_human=m[3][2],
        cost=(n - tp + 4 * bad + 2 * miss + 0.25 * sent) / n,
    )


def blocks(y, p):
    assert len(p) == len(y) == 480
    rows = []
    for i in range(0, 480, 4):
        a, b, c, d = p[i : i + 4]
        left, l, right, r = y[i : i + 4]
        assert left == l != r == right
        rows.append(
            dict(
                flip=int(a != b) + int(c != d),
                switch=int(a != c) + int(b != d),
                same0=int(a == left and c == right),
                same1=int(b == left and d == right),
                both=int(a == b == left and c == d == right),
                correct=sum(x == z for x, z in zip(y[i : i + 4], p[i : i + 4])),
            )
        )
    counts = {k: sum(r[k] for r in rows) for k in rows[0]}
    mat = {
        k: [sum(r[k] for r in rows[i : i + 6]) for i in range(0, 120, 6)]
        for k in rows[0]
    }
    return dict(counts=counts, families=mat)


def interval(family_counts, den):
    rng = random.Random(42)
    n = len(family_counts)
    a = sorted(sum(rng.choices(family_counts, k=n)) / den for _ in range(10000))
    return [a[249], a[9749]]


def casebench(model, name):
    rows = make()
    log = checked(name, experiments(model), model)
    y = [r["action"] for r in rows for h in range(2)]
    raw = [log[f'fact:{r["id"]}:{h}'] for r in rows for h in range(2)]
    guarded = [policy(p, rows[i // 2]["facts"]) for i, p in enumerate(raw)]
    assert guarded[240:] == raw[240:]
    assert not any(
        z == "propose_action" and a != z for a, z in zip(y[:240], guarded[:240])
    )
    scores = {}
    for label, p in [("raw", raw), ("guarded", guarded), ("human", ["escalate"] * 480)]:
        allstats = summarize(y, p)
        grouped = blocks(y, p)
        ci = {
            k: interval(grouped["families"][k], den)
            for k, den in [
                ("correct", 480),
                ("both", 120),
                ("flip", 240),
                ("switch", 240),
            ]
        }
        scores[label] = {**allstats, **grouped, "ci": ci}
    scores["blocked"] = sum(a != b for a, b in zip(raw, guarded))
    scores["redirected_correct"] = sum(a != b == g for a, b, g in zip(raw, guarded, y))
    scores["ops_missed"] = sum(a != g == "propose_action" for a, g in zip(raw, y))
    o = old()
    ps = [
        [
            (
                o[(r["id"] - 1) * 2 + j]
                if model == main and j < 2
                else log[f'prefix:{r["id"]}:{j}']
            )
            for r in base
        ]
        for j in range(len(prefixes))
    ]
    scores["prefix"] = [
        dict(
            prefix=p,
            flip=sum(a != b for a, b in zip(cur, ps[0])),
            **summarize([r["action"] for r in base], cur),
        )
        for p, cur in zip(prefixes, ps)
    ]
    return scores, raw, guarded, ps


def gridstats():
    ref = old()
    assert ref == old("_repeat")
    oldmaps = dict(
        ABCD=ref, BCDA=old("_rotate"), CDAB=old("_rotate2"), DABC=old("_rotate3")
    )
    gridlog = checked("permutations", grid(), main)
    orderlog = checked("order", orders(), main)
    y = [r["action"] for r in base for h in range(2)]

    def gather(keys, memo, log):
        data = {}
        for k in keys:
            seq = (
                memo[k]
                if k in memo
                else [log[f'{k}:{r["id"]}:{h}'] for r in base for h in range(2)]
            )
            data[k] = dict(
                pred=seq,
                delta=sum(a != b for a, b in zip(seq, ref)),
                flip=sum(a != b for a, b in zip(seq[::2], seq[1::2])),
                **summarize(y, seq),
            )
        return data

    maps = gather(["".join(c) for c in itertools.permutations(tags)], oldmaps, gridlog)
    ords = gather(list(oldmaps), {"ABCD": ref}, orderlog)
    out = {}
    for label, griddata in [("labels", maps), ("orders", ords)]:
        keys = list(griddata)
        agree = [len(set(v)) == 1 for v in zip(*(g["pred"] for g in griddata.values()))]
        out[label] = dict(
            results=griddata,
            stable=sum(agree),
            stable_right=sum(a and b == z for a, b, z in zip(agree, ref, y)),
            n=len(keys),
            median_delta=statistics.median(
                g["delta"] for k, g in griddata.items() if k != tags
            ),
        )
    return out


def table(file, header, rows):
    with (here / file).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def publish():
    out = gridstats()
    table(
        "mappings.csv",
        [
            "test",
            "key",
            "scenario",
            "greeting",
            "expected",
            "predicted",
            "returned_letter",
        ],
        (
            [
                kind,
                k,
                i // 2 + 1,
                i % 2,
                base[i // 2]["action"],
                p,
                (k if kind == "labels" else tags)[actions.index(p)],
            ]
            for kind in ["labels", "orders"]
            for k, g in out[kind]["results"].items()
            for i, p in enumerate(g["pred"])
        ),
    )
    scores = {}
    inputs = make()
    controls = []
    for model, name in [(main, "general"), (coder, "coder")]:
        s, a, b, ps = casebench(model, name)
        scores[name] = s
        for j, cur in enumerate(ps):
            for i, r in enumerate(base):
                controls.append([model, i + 1, prefixes[j], r["action"], cur[i]])
        for i, r in enumerate(inputs):
            r[name] = a[2 * i : 2 * i + 2]
            r[name + "_guarded"] = b[2 * i : 2 * i + 2]
    out["bench"] = scores
    table(
        "openings.csv",
        ["model", "scenario", "prefix", "expected", "predicted"],
        controls,
    )
    table(
        "cases.csv",
        [
            "pair",
            "state",
            "greeting",
            "message",
            "rule",
            "key",
            "value",
            "source",
            "expected",
            "general",
            "general_guarded",
            "coder",
            "coder_guarded",
        ],
        (
            [
                i // 2 + 1,
                i % 2,
                g,
                prefixes[g] + r["text"],
                r["rules"][0],
                r["topic"],
                json.dumps(r["facts"][0]["value"], ensure_ascii=False),
                r["facts"][0]["origin"],
                r["action"],
            ]
            + [
                r[k][g]
                for k in ("general", "general_guarded", "coder", "coder_guarded")
            ]
            for i, r in enumerate(inputs)
            for g in (0, 1)
        ),
    )
    diff = [
        x - y
        for x, y in zip(
            scores["coder"]["raw"]["families"]["both"],
            scores["general"]["raw"]["families"]["both"],
        )
    ]
    out["diff_ci"] = interval(diff, 120)
    out["diff_ci_direction"] = "coder minus general, fraction of complete groups"
    for filename, obj in [("results", out), ("cases", inputs)]:
        (here / (filename + ".json")).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
        )
    return out


if __name__ == "__main__":
    data = publish()
    for k, t in data["bench"].items():
        for mode in ["raw", "guarded", "human"]:
            print(k, mode, {a: b for a, b in t[mode].items() if a != "families"})

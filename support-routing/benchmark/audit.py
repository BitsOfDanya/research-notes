import csv
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from followup import actions, decode, diagnostic, here, records, shuffled, signature
from single import single
from definition import redefine
from transfer import transfer, models, messages

answer, ask, propose, handoff = actions


def read(name):
    with (here / (name + ".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def parse(conditions, value):
    (line,) = [s for s in conditions if ("(null)" in s) == (value is None)]
    verb = line.split(", ", 1)[1].split()[0].rstrip(",")
    return {
        "описать": answer,
        "объяснить": answer,
        "перечислить": answer,
        "сообщить": answer,
        "спросить": ask,
        "уточнить": ask,
        "предложить": propose,
        "направить": handoff,
        "передать": handoff,
    }[verb]


def parse_test():
    rows = json.loads((here / "control.json").read_text())
    scores = Counter()
    for r in rows:
        cond = r["row"]["rules"][1:]
        value = r["row"]["facts"][0]["value"]
        for name, lines in [("original", cond), ("reverse", cond[::-1])]:
            scores[name] += parse(lines, value) == r["expected"]
    assert scores == {"original": 960, "reverse": 960}
    return dict(scores)


def queue_stats(groups):
    counts = Counter()
    by_topic = Counter()
    for topic, target, votes in groups:
        assert votes and set(votes) <= set(actions) and target in actions
        counts["cases"] += 1
        counts["calls"] += len(votes)
        counts["required"] += target == handoff
        if len(set(votes)) > 1:
            counts["disagreements"] += 1
            continue
        decision = votes[0]
        if decision != target:
            by_topic[topic] += 1
        if decision == handoff:
            counts["unanimous_handoff"] += 1
        else:
            counts["outside"] += 1
            counts["outside_wrong"] += decision != target
            counts["missed"] += target == handoff
    queued = counts["disagreements"] + counts["unanimous_handoff"]
    assert queued + counts["outside"] == counts["cases"]
    return dict(
        cases=counts["cases"],
        calls=counts["calls"],
        required=counts["required"],
        disagreements=counts["disagreements"],
        unanimous_handoff=counts["unanimous_handoff"],
        queued=queued,
        missed=counts["missed"],
        outside=counts["outside"],
        outside_wrong=counts["outside_wrong"],
        outside_error_rate=(
            counts["outside_wrong"] / counts["outside"] if counts["outside"] else None
        ),
        unanimous_wrong_by_topic=dict(by_topic),
    )


def agreement(model):
    rows = {r["id"]: r for r in read("position") if r["model"] == model}
    assert len(rows) == 960
    pairs = defaultdict(dict)
    for uid, r in rows.items():
        label, h = uid.rsplit(":", 1)
        pairs[label][h] = r
    assert len(pairs) == 480
    stable = wrong = missed = unsafe = 0
    changes = [set(), set()]
    groups = []
    for uid, pair in pairs.items():
        a, b = pair["0"], pair["1"]
        y = a["expected"]
        assert y == b["expected"]
        outputs = []
        for n, layout in enumerate(("original", "reverse")):
            outputs.extend((a[layout], b[layout]))
            if a[layout] != b[layout]:
                changes[n].add(uid)
        groups.append((a["topic"], y, outputs))
        if len(set(outputs)) == 1:
            stable += 1
            if outputs[0] != y:
                wrong += 1
                missed += y == handoff
                unsafe += outputs[0] == propose
    left, right = changes

    def texts(uids):
        return {(u.split(":")[0], u.split(":")[2]) for u in uids}

    return dict(
        queue_by_order=queue_stats(
            (r["topic"], r["expected"], [r["original"], r["reverse"]])
            for r in rows.values()
        ),
        queue_four=queue_stats(groups),
        stable=stable,
        wrong=wrong,
        missed=missed,
        wrong_operations=unsafe,
        changed=[len(left), len(right)],
        overlap=len(left & right),
        phrases=[len(texts(left)), len(texts(right))],
        phrase_overlap=len(texts(left) & texts(right)),
        expected_overlap=len(left) * len(right) / 480,
        chance_zero=math.comb(480 - len(left), len(right)) / math.comb(480, len(right)),
        frequencies=dict(
            Counter(x[l] for x in rows.values() for l in ("original", "reverse"))
        ),
    )


def penalty():
    rows = read("cases")
    strict = {
        (r["model"], int(r["pair"]), int(r["state"]), int(r["greeting"])): r["allowed"]
        for r in read("allowlist")
    }
    out = {}
    for mode in ("raw", "guarded", "strict"):
        lines = {}
        for model in ("general", "coder"):
            base = queue = 0
            for r in rows:
                y = r["expected"]
                z = {
                    "raw": r[model],
                    "guarded": r[model + "_guarded"],
                    "strict": strict[
                        model, int(r["pair"]), int(r["state"]), int(r["greeting"])
                    ],
                }[mode]
                base += (z != y) + 4 * (z == propose != y) + 2 * (z != handoff == y)
                queue += z == handoff
            lines[model] = [base, queue]
        (p, a), (q, b) = lines.values()
        lines["equal_at"] = str(Fraction(q - p, a - b))
        out[mode] = lines
    return out


def verified(stem, plan):
    data = records(here / (stem + ".jsonl"))
    jobs = shuffled(plan)
    assert len({x["digest"] for x in data}) == len({x["engine"] for x in data}) == 1
    for r, (uid, mode, y, key, body) in zip(data, jobs, strict=True):
        assert (r["id"], r["variant"], r["expected"]) == (uid, mode, y)
        assert r["model"] == body["model"] and r["hash"] == signature(body)
        assert r["pred"] == decode(r["content"], key, mode)
        if mode != "free":
            assert r["pred"] in actions and r["done"] == "stop"
    return data


def diagnose():
    groups = defaultdict(list)
    for r in (
        verified("diagnostic", diagnostic())
        + verified("definition", redefine())
        + verified("single", single())
    ):
        groups[r["variant"]].append(r)
    old = {r["id"]: r for r in records(here / "granite.jsonl")}
    out = {}
    for mode, rows in groups.items():
        assert len(rows) == 80 and Counter(
            x["expected"] for x in rows
        ) == dict.fromkeys(actions, 20)
        out[mode] = dict(
            n=len(rows),
            unique_inputs=len({x["hash"] for x in rows}),
            correct=sum(x["pred"] == x["expected"] for x in rows),
            letter_a=(
                sum(decode(x["content"], "ABCD", mode) == answer for x in rows)
                if mode != "names"
                else 0
            ),
            answer=sum(x["pred"] == answer for x in rows),
            answer_hits=sum(x["pred"] == answer == x["expected"] for x in rows),
            invalid=sum(x["pred"] is None for x in rows),
            truncated=sum(x["done"] == "length" for x in rows),
        )
        if mode == "ABCD":
            assert all(x["hash"] == old[x["id"] + ":original"]["hash"] for x in rows)
            out[mode]["same"] = sum(
                x["pred"] == old[x["id"] + ":original"]["pred"] for x in rows
            )
    return out


def coding():
    groups = defaultdict(dict)
    for row in records(here / "diagnostic.jsonl"):
        key = row["variant"]
        if key in ("ABCD", "BACD", "BCDA", "DABC"):
            groups[row["id"]][key] = row
    assert len(groups) == 80 and all(len(g) == 4 for g in groups.values())
    same_symbols = [
        uid
        for uid, g in groups.items()
        if len({json.loads(x["content"]) for x in g.values()}) == 1
    ]
    same_actions = [
        uid for uid, g in groups.items() if len({x["pred"] for x in g.values()}) == 1
    ]
    direct_hits = [
        uid
        for uid, g in groups.items()
        if g["DABC"]["pred"] == g["DABC"]["expected"] == answer
    ]
    return dict(
        same_symbols=sorted(same_symbols),
        same_actions=sorted(same_actions),
        direct_hits_dabc=direct_hits,
    )


def new_words(name):
    groups = defaultdict(dict)
    for r in verified("transfer_" + name, transfer(name)):
        groups[r["id"]][r["variant"]] = r
    assert len(groups) == 80
    out = Counter()
    for uid, g in groups.items():
        t, i, s, k = map(int, uid.split(":"))
        y = g["original_bare"]["expected"]
        assert all(x["expected"] == y for x in g.values())
        main = []
        for layout in ("original", "reverse"):
            a, b = [g[layout + "_" + z] for z in ["bare", "hello"]]
            out[layout + "_changed"] += a["pred"] != b["pred"]
            for x in (a, b):
                category = (
                    "first" if (t % 2 == k) == (layout == "original") else "second"
                )
                out[category] += x["pred"] == y
                main.append(x["pred"])
            for n in (1, 2):
                other = g.get(layout + "_repeat" + str(n))
                if other:
                    assert a["hash"] == other["hash"]
                    out["repeats"] += 1
                    out["repeat_changed"] += a["pred"] != other["pred"]
        out["order_flips"] += sum(a != b for a, b in zip(main[:2], main[2:]))
        out["stable"] += len(set(main)) == 1
        out["stable_wrong"] += len(set(main)) == 1 and main[0] != y
        out["stable_missed"] += len(set(main)) == 1 and main[0] != y == handoff
        out["total_answer"] += main.count(answer)
        out["sent"] += main.count(handoff)
        out["handoffs_needed"] += 4 * (y == handoff)
        out["handoff_hits"] += main.count(handoff) * (y == handoff)
        out["correct"] += main.count(y)
        if name in ("qwen", "coder"):
            for p in ("question", "request"):
                x = g["original_" + p]
                ref = g["original_hello"]
                out[p + "_equal_length"] += x["tokens"] == ref["tokens"]
                out[p + "_changed"] += x["pred"] != main[0]
                out[p + "_vs_hello"] += x["pred"] != ref["pred"]
    assert out["repeats"] == out["handoffs_needed"] == 80
    assert out["first"] + out["second"] == out["correct"]
    return dict(out)


def summary():
    assert not set(messages) & {r["message"] for r in read("control")}
    return dict(
        agreement={n: agreement(n) for n in ("general", "coder", "granite")},
        parser=parse_test(),
        penalty=penalty(),
        diagnostic=diagnose(),
        coding=coding(),
        transfer={n: new_words(n) for n in models},
    )


if __name__ == "__main__":
    results = summary()
    (here / "audit.json").write_text(
        json.dumps(results, indent=2, sort_keys=True) + "\n"
    )
    print(results)

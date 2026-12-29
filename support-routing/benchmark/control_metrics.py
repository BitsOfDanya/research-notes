import json, csv, hashlib
from collections import defaultdict, Counter
from control import dataset, plan, decide
from run import main, coder, actions, tags, here, query
from metrics import checked, summarize, blocks

systems = ("python", "general", "coder")


def grouped(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return list(groups.values())


def score(groups, name):
    return sum(all(x[name] == x["expected"] for x in g) for g in groups)


def changes(groups, name):
    return sum(a[name] != b[name] for a, b in groups)


def original():
    with (here / "cases.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        v = json.loads(r["value"])
        r["python"] = decide(v, r["source"])
        assert (v is None) == (r["expected"] == "ask_details")
        if r["expected"] == "propose_action":
            assert r["source"] == "tool_observation"
    gold = [r["expected"] for r in rows]
    out = {}
    for s in systems:
        p = [r[s] for r in rows]
        u = summarize(gold, p)
        u.update(blocks(gold, p)["counts"])
        u["transitions"] = {}
        for k in ["CA", "CD", "BD", "AB"]:
            pairs = [
                g
                for g in grouped(rows, ["pair"])
                if "".join(tags[actions.index(g[j]["expected"])] for j in (0, 2)) == k
            ]
            assert len(pairs) == 30
            u["transitions"][k] = score(pairs, s)
        out[s] = u
    return out


def control():
    data = (here / "control.json").read_bytes()
    assert (
        hashlib.sha256(data).hexdigest()
        == "ca03894a47a9bf195bcaa4f5f95989741e4583feccd6de948cc547ab5dc4e9eb"
    )
    rows = json.loads(data)
    assert rows == list(dataset())
    assert len(set(query(row, p) for _, row, p, _, _ in plan())) == len(rows) == 960
    assert Counter(r["expected"] for r in rows) == dict.fromkeys(actions, 240)
    for n, m in [("general", main), ("coder", coder)]:
        log = checked("control_" + n, plan(), m)
        for r in rows:
            r[n] = log[r["id"]]
    keys = ["topic", "policy", "wording", "origin", "state", "greeting"]

    def omit(*drop):
        return grouped(rows, [k for k in keys if k not in drop])

    groups = omit("policy")
    assert len(groups) == 240
    for g in groups:
        assert {r["expected"] for r in g} == set(actions)
        assert len(set(r["python"] for r in g)) == 1
        assert len({r["row"]["text"] for r in g}) == 1
    for key in ["origin", "state", "greeting"]:
        assert len(omit(key)) == 480
        assert all(
            (a["expected"] == b["expected"]) == (key != "state") for a, b in omit(key)
        )
    out = {}
    for s in systems:
        u = summarize([r["expected"] for r in rows], [r[s] for r in rows])
        u["policy4"] = score(groups, s)
        u["unique"] = dict(Counter(len(set(r[s] for r in g)) for g in groups))
        u["correct4"] = dict(
            Counter(sum(r[s] == r["expected"] for r in g) for g in groups)
        )
        u["fact4"] = score(omit("state", "greeting"), s)
        u["full8"] = score(omit("state", "greeting", "origin"), s)
        for key in ["origin", "greeting", "state"]:
            g = omit(key)
            u[key + "_flips"] = changes(g, s)
            u[key + "_ok"] = score(g, s)
        u["by_topic"] = {
            t[0]["topic"]: score(
                grouped(t, ["wording", "origin", "state", "greeting"]), s
            )
            for t in grouped(rows, ["topic"])
        }
        u["by_state"] = [
            score([[r] for r in rows if r["state"] == i], s) for i in (0, 1)
        ]
        u["by_branch"] = [
            score(
                [
                    [r]
                    for r in rows
                    if (int(r["id"].split(":")[0]) % 2) ^ r["state"] == i
                ],
                s,
            )
            for i in (0, 1)
        ]
        u["other_branch"] = sum(
            int(a[s] == b["expected"]) + int(b[s] == a["expected"])
            for a, b in omit("state")
        )
        u["outside"] = u["n"] - u["ok"] - u["other_branch"]
        u["reversed"] = sum(
            a[s] == b["expected"] and b[s] == a["expected"] for a, b in omit("state")
        )
        out[s] = u
    assert out["python"]["ok"] == 240 and out["python"]["policy4"] == 0
    with (here / "control.csv").open("w", encoding="utf-8-sig") as f:
        fields = (
            ["id"] + keys + ["value", "message", "rules", "expected"] + list(systems)
        )
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            sample = r["row"]
            writer.writerow(
                {
                    **{k: r[k] for k in fields if k in r},
                    "value": json.dumps(r["value"], ensure_ascii=False),
                    "message": ("Добрый день. " if r["greeting"] else "")
                    + sample["text"],
                    "rules": " ".join(sample["rules"]),
                }
            )
    return out


if __name__ == "__main__":
    summary = {"original": original(), "control": control()}
    (here / "control_results.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2)
    )
    print(json.dumps(summary["control"], ensure_ascii=False))

from experiment import actions, specs, jobs, root
import json, csv, hashlib


def load(path):
    return list(map(json.loads, (root / path).read_text().splitlines()))


def verify():
    plan = jobs("test", specs)
    archive = []
    for name in ["qwen", "qwen_repeat"]:
        original = {
            r["input"]: "ABCD"[actions.index(r["pred"])]
            for r in load("../pilot/" + name + ".jsonl")
            if r["mode"] == "full"
        }
        assert len(original) == 72
        archive.append(original)
    assert archive[0] == archive[1]
    data = load("main.jsonl")
    assert len(data) == 432
    responses = {}
    for i, (row, (meta, request)) in enumerate(
        zip(data, plan + plan[::-1], strict=True)
    ):
        assert all(row[k] == v for k, v in meta.items())
        assert row["rep"] == i // 216 and row["done"] == "stop"
        assert (
            row["hash"]
            == hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        )
        assert row["pred"] == json.loads(row["raw"]) and row["pred"] in list("ABCD")
        uid, variant, h = meta["id"], meta["mode"], meta["hello"]
        responses[uid, variant, h, row["rep"]] = row
        if variant == "original":
            responses[uid, "old", h, 0] = {
                "pred": archive[0][request["messages"][1]["content"]]
            }
    for i in range(1, 37):
        assert (
            responses[i, "strip", True, 0]["hash"]
            == responses[i, "strip", False, 0]["hash"]
            == responses[i, "original", False, 0]["hash"]
        )
    return responses


def score(R):
    output = []
    for i in range(1, 37):
        item = {"id": i, "gold": R[i, "original", True, 0]["gold"]}
        for variant in ["old", *specs]:
            for rep in range(1 if variant == "old" else 2):
                item[variant + str(rep)] = "".join(
                    R[i, variant, h, rep]["pred"] for h in [False, True]
                )
        output.append(item)
    return output


def stats(data, k):
    p = [x[k] for x in data]
    gold = "".join(x["gold"] * 2 for x in data)
    pred = "".join(p)
    ref = "".join(x["original0"] for x in data)
    return dict(
        changed=[i + 1 for i, (a, b) in enumerate(p) if a != b],
        correct=[sum(x["gold"] == x[k][j] for x in data) for j in [0, 1]],
        stable_correct=sum(x["gold"] * 2 == x[k] for x in data),
        stable_wrong=sum(x[k][0] == x[k][1] != x["gold"] for x in data),
        sent=pred.count("D"),
        missed=sum(a == "D" != b for a, b in zip(gold, pred)),
        total_changed=sum(b != c for b, c in zip(ref, pred)),
        fixed=sum(b != a == c for a, b, c in zip(gold, ref, pred)),
        broken=sum(b == a != c for a, b, c in zip(gold, ref, pred)),
        other_error=sum(
            b != a and a != c and b != c for a, b, c in zip(gold, ref, pred)
        ),
        no_intro_changes=sum(x[k][0] != x["original0"][0] for x in data),
    )


def analyse():
    data = score(verify())
    out = {k: stats(data, k) for k in list(data[0])[2:]}
    for k in specs:
        out[k + "0"]["repeat_diff"] = sum(
            a != b for x in data for a, b in zip(x[k + "0"], x[k + "1"])
        )
    with (root / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
    (root / "summary.json").write_text(json.dumps(out, indent=2) + "\n")
    for k, v in out.items():
        print(k, v)
    for item in data:
        if item["id"] in (5, 8, 27) or item["original0"] != item["rule0"]:
            print(item)


if __name__ == "__main__":
    analyse()

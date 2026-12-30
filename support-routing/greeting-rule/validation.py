from experiment import jobs, run, specs, root
from analyse import load, stats
import hashlib, json, csv
import sys


def check():
    a, b = [
        json.loads((root.parent / "pilot" / f).read_text())
        for f in ("pairs.json", "val_pairs.json")
    ]
    assert not ({x["text"] for x in a} & {x["text"] for x in b})
    print("texts", len(set(x["text"] for x in b)))
    R = {}
    for row, (m, request) in zip(load("validation.jsonl"), plan, strict=True):
        assert all(row[k] == v for k, v in m.items()) and row["done"] == "stop"
        assert (
            row["hash"]
            == hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        )
        assert row["pred"] == json.loads(row["raw"]) and row["pred"] in list("ABCD")
        R[m["id"], m["mode"], m["hello"]] = row["pred"]
    data = [
        dict(
            id=i,
            gold="ABCD"[
                ["answer", "ask_details", "propose_action", "escalate"].index(
                    x["action"]
                )
            ],
            **{k + "0": "".join(R[i, k, h] for h in (False, True)) for k in modes}
        )
        for i, x in enumerate(b, 1)
    ]
    assert len(R) == 128 and len(data) == 32
    for k in modes:
        print(k, stats(data, k + "0"))
    with (root / "validation.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
    for x in data:
        if x["original0"] != x["rule0"]:
            print(x)


modes = {k: specs[k] for k in ["original", "rule"]}
plan = jobs("val", modes)
if __name__ == "__main__":
    if "--run" in sys.argv:
        run("validation", plan)
    check()

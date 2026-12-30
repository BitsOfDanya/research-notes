import collections
import csv
import json
from pathlib import Path

from analyse import analyse
from queues import simulate, transfer
from validation import check

root = Path(__file__).resolve().parent


def replay():
    rows = [json.loads(line) for line in (root / "main.jsonl").read_text().splitlines()]
    outputs = collections.defaultdict(set)
    for x, y in zip(rows, reversed(rows), strict=True):
        assert x["hash"] == y["hash"]
        outputs[x["hash"]].add(x["raw"])
    assert len(outputs) == 144 and all(len(v) == 1 for v in outputs.values())
    data = list(csv.DictReader((root / "results.csv").open()))
    assert all(x["old0"] == x["original0"] == x["original1"] for x in data)
    for name, expected in [
        ("original", (3, 34)),
        ("rule", (1, 39)),
        ("strip", (0, 34)),
    ]:
        pairs = [(x["gold"], *x[name + "0"]) for x in data]
        observed = sum(a != b for _, a, b in pairs), sum(
            (a == k) + (b == k) for k, a, b in pairs
        )
        assert observed == expected
    assert [data[4][x] for x in ("original0", "rule0", "strip0")] == ["CB", "CC", "CC"]


def queue_crosscheck():
    batches = collections.defaultdict(list)
    for r in csv.DictReader((root.parent / "benchmark" / "position.csv").open()):
        if r["model"] == "coder":
            uid, opening = r["id"].rsplit(":", 1)
            batches[uid].append((opening, r["original"], r["reverse"], r["expected"]))
    counts = collections.Counter()
    calls = 0
    for pair in batches.values():
        a, b = sorted(pair)
        votes = a[1:3] + b[1:3]
        label = a[-1]
        if "escalate" not in votes and len(set(votes)) > 1:
            counts[
                (
                    "required"
                    if label == "escalate"
                    else "correct" if label == votes[0] else "wrong"
                )
            ] += 1
        calls += 1 + sum(
            len(set(votes[:n])) == 1 and votes[0] != "escalate" for n in range(1, 4)
        )
    assert calls == 1413 and counts == dict(required=6, correct=35, wrong=69)
    data = list(csv.DictReader((root / "queue.csv").open()))
    assert data == [
        {k: str(v) for k, v in row.items()} for row in simulate() + transfer()
    ]


if __name__ == "__main__":
    analyse()
    replay()
    check()
    v = list(csv.DictReader((root / "validation.csv").open()))
    assert [sum(x[k].count(x["gold"]) for x in v) for k in ["original0", "rule0"]] == [
        28,
        33,
    ]
    assert [sum(x[k][0] != x[k][1] for x in v) for k in ["original0", "rule0"]] == [
        6,
        5,
    ]
    assert (v[20]["gold"], v[20]["original0"], v[20]["rule0"]) == ("D", "DD", "AD")
    queue_crosscheck()
    print("OK")

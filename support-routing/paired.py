import csv
from collections import Counter
from pathlib import Path

root = Path(__file__).parent / "benchmark"


def compare(name, model):
    with (root / (name + ".csv")).open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    keys = (
        ["pair", "state", "source", "rule", "key", "value", "expected"]
        if name == "cases"
        else [
            "topic",
            "policy",
            "wording",
            "origin",
            "state",
            "value",
            "rules",
            "expected",
        ]
    )
    counts = Counter()
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        assert all(a[k] == b[k] for k in keys)
        assert (a["greeting"], b["greeting"]) == ("0", "1")
        assert b["message"] == "Добрый день. " + a["message"]
        if a[model] != b[model]:
            kind = (
                "broken"
                if a[model] == a["expected"]
                else "fixed" if b[model] == b["expected"] else "both_wrong"
            )
            counts[kind] += 1
    correct = [sum(r[model] == r["expected"] for r in rows[i::2]) for i in [0, 1]]
    assert correct[1] - correct[0] == counts["fixed"] - counts["broken"]
    print(
        name,
        model,
        "correct before/after",
        correct,
        "changed",
        sum(counts.values()),
        dict(counts),
    )
    return counts


if __name__ == "__main__":
    for name in ["cases", "control"]:
        for model in ["general", "coder"]:
            compare(name, model)

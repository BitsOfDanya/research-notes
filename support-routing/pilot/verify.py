from pathlib import Path
import json
from collections import Counter

root = Path(__file__).resolve().parent
load = lambda f: json.loads((root / (f + ".json")).read_text())
results = load("summary")
for method, pairs in results["pairs"].items():
    rows = load("fresh" if method == "fresh" else "pairs")
    s = results["summary"][method]
    assert len(rows) == len(pairs)
    a, b = zip(*pairs)
    assert [sum(x == r["action"] for r, x in zip(rows, side)) for side in (a, b)] == s[
        "correct"
    ]
    assert s["correct"][1] - s["correct"][0] == s["fixed"] - s["broken"]
    assert (
        sum(x != y for x, y in pairs)
        == s["changed"]
        == s["fixed"] + s["broken"] + s["both_wrong"]
    )
    print(
        method,
        s["correct"],
        s["changed"],
        s.get("different_from_original", ""),
        s["macroF1"],
    )
assert results["pairs"]["repeat"] == results["pairs"]["Qwen full"]
assert results["summary"]["Qwen full"]["correct"] == [17, 17]
assert results["summary"]["rotate"]["different_from_original"] == 38
assert results["summary"]["names"]["correct"] == [21, 20]
assert len(set(r["text"] for r in load("pairs"))) == 22
assert sum(r["action"] == "escalate" for r in load("pairs")) == 17
for name in ("MiniLM", "TF-IDF", "BGE-M3"):
    for split, f in [("test", "pairs"), ("validation", "val_pairs")]:
        rows = load(f)
        v = [r["variants"] for r in load(name)[split]]
        print(
            name,
            split,
            "смены по парам, по уникальным текстам, смены соседа, три вступления",
            sum(z[0]["action"] != z[1]["action"] for z in v),
            len(
                {r["text"] for z, r in zip(v, rows) if z[0]["action"] != z[1]["action"]}
            ),
            sum(z[0]["text"] != z[1]["text"] for z in v),
            sum(len({z[i]["action"] for i in (1, 5, 6)}) > 1 for z in v),
        )
core = ["Qwen full", "rotate", "rotate2", "rotate3"]
counts = Counter(
    len(set(labels))
    for labels in zip(
        *[[x for pair in results["pairs"][k] for x in pair] for k in core]
    )
)
print("Разных решений в четырёх кодировках", counts)
assert sum(counts.values()) == 72

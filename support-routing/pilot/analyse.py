from pathlib import Path
from collections import Counter
import json, statistics

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / (name + ".json")).read_text())


rows = read("pairs")
prefix = "Добрый день. "
q = [json.loads(l) for l in (root / "qwen.jsonl").read_text().splitlines()]
cache = {rec["input"]: rec["pred"] for rec in q}


def question(mode, r, hi):
    ctx = ""
    if mode in ("full", "rules"):
        ctx += "Правила компании\n" + "\n".join(r["rules"]) + "\n"
    if mode in ("full", "facts"):
        ctx += "Факты\n" + json.dumps(r["facts"], ensure_ascii=False) + "\n"
    return ctx + "Обращение\n" + (prefix if hi else "") + r["text"]


def measure(rows, ab, field="action"):
    gold = [r[field] for r in rows]
    keep = [a != b for a, b in ab]
    unique = {r["text"] for r, f in zip(rows, keep) if f}
    right = [sum(pair[i] == y for pair, y in zip(ab, gold)) for i in [0, 1]]
    changes = [(r["id"], a, b, y) for r, (a, b), y in zip(rows, ab, gold) if a != b]
    macro = []
    for side in zip(*ab):
        macro.append(
            round(
                statistics.mean(
                    2
                    * sum(g == v == c for g, v in zip(gold, side))
                    / (gold.count(c) + side.count(c))
                    for c in set(gold)
                ),
                4,
            )
        )
    return dict(
        correct=right,
        changed=sum(keep),
        texts=len(unique),
        fixed=sum(b == y for _, a, b, y in changes),
        broken=sum(a == y for _, a, b, y in changes),
        both_wrong=sum(a != y != b for _, a, b, y in changes),
        macroF1=macro,
        changes=changes,
    )


allpairs = {}
for mode in ["text", "rules", "facts", "full"]:
    ab = [tuple(cache[question(mode, r, h)] for h in [False, True]) for r in rows]
    allpairs["Qwen " + mode] = ab
    print(mode, len([x for x in q if x["mode"] == mode]), measure(rows, ab))
for name in ["TF-IDF", "MiniLM", "BGE-M3"]:
    if not (root / (name + ".json")).exists():
        continue
    import math

    assert all(
        math.isfinite(v["sim"])
        for rr in read(name).values()
        for r in rr
        for v in r["variants"]
    )
    for split in ["test", "validation"]:
        rec = read(name)[split]
        if split == "test":
            data = rows
        else:
            data = read("val_pairs")
        ab = [tuple(p["action"] for p in r["variants"][:2]) for r in rec]
        print(name, split, measure(data, ab))
        if split == "test":
            allpairs[name] = ab
            print(
                name,
                "extra",
                [
                    (
                        v["prefix"],
                        sum(
                            x["variants"][j]["action"] != x["variants"][0]["action"]
                            for x in rec
                        ),
                    )
                    for j, v in enumerate(rec[0]["variants"])
                ],
            )
summary = {k: measure(rows, v) for k, v in allpairs.items()}
(root / "summary.json").write_text(
    json.dumps(dict(summary=summary, pairs=allpairs), ensure_ascii=False, indent=2)
)
for variant in ["repeat", "rotate", "rotate2", "rotate3", "fresh", "names"]:
    path = root / ("qwen_" + variant + ".jsonl")
    if not path.exists():
        continue
    sample = read("fresh") if variant == "fresh" else rows
    answers = {
        rec["input"]: rec["pred"]
        for rec in map(json.loads, path.read_text().splitlines())
    }
    if len(answers) != len(sample) * 2:
        continue
    ab = [tuple(answers[question("full", r, h)] for h in [False, True]) for r in sample]
    allpairs[variant] = ab
    summary[variant] = measure(sample, ab)
    print(variant, summary[variant])
    if variant != "fresh":
        summary[variant]["different_from_original"] = sum(
            cache[k] != v for k, v in answers.items()
        )
(root / "summary.json").write_text(
    json.dumps(dict(summary=summary, pairs=allpairs), ensure_ascii=False, indent=2)
)

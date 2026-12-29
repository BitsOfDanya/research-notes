import csv
import json
from collections import Counter
from math import ceil
from statistics import median
from random import Random

from clause_order import check_inputs, repeats, swapped
from control import dataset, plan
from granite import interleaved, model as granite
from metrics import checked
from run import here, main, coder


def read(stem):
    return [json.loads(s) for s in (here / (stem + ".jsonl")).read_text().splitlines()]


def latency(records):
    values = sorted(x["ms"] for x in records)
    return {
        "n": len(values),
        "median_ms": median(values),
        "p95_ms": values[ceil(0.95 * len(values)) - 1],
    }


def predictions(name, model):
    if name == "granite":
        data = checked("granite", interleaved(), model)
        records = read("granite")
        original, reverse = (
            {uid: data[uid + ":" + suffix] for uid, *_ in plan()}
            for suffix in ["original", "reverse"]
        )
        timing = {
            suffix: latency([r for r in records if r["id"].endswith(suffix)])
            for suffix in ("original", "reverse")
        }
        again = {}
    else:
        original = checked("control_" + name, plan(), model)
        reverse = checked("swapped_" + name, swapped(), model)
        again = checked("repeat_" + name, repeats(), model)
        initial, other, repeat = (
            read(prefix + name) for prefix in ("control_", "swapped_", "repeat_")
        )
        records = initial + other + repeat
        timing = {"original": latency(initial), "reverse": latency(other)}
        hashes = {r["id"]: r["hash"] for r in initial}
        assert all(hashes[r["id"]] == r["hash"] for r in repeat)
    assert len({x["digest"] for x in records}) == 1
    assert len({x["hash"] for x in records}) == 1920
    assert original.keys() == reverse.keys()
    return (
        original,
        reverse,
        dict(
            timing=timing,
            repeated=len(again),
            repeat_flips=[uid for uid, v in again.items() if v != original[uid]],
        ),
    )


def by_position(rows):
    n = len(rows)
    correct = lambda key: sum(r[key] == r["expected"] for r in rows)
    first, second = correct("first"), correct("second")
    both = sum(r["first"] == r["second"] == r["expected"] for r in rows)
    flips = sum(r["first"] != r["second"] for r in rows)
    return dict(
        n=n,
        original=correct("original"),
        reverse=correct("reverse"),
        first=first,
        second=second,
        gap_pp=round(100 * (first - second) / n, 4),
        both=both,
        first_only=first - both,
        second_only=second - both,
        neither=n - first - second + both,
        flips=flips,
        wrong_flips=flips - first - second + 2 * both,
        stable_wrong=n - flips - both,
    )


def greeting(rows, key):
    counts = Counter()
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        assert a["id"][:-1] == b["id"][:-1] and a["expected"] == b["expected"]
        if a[key] == b[key]:
            continue
        if a[key] == a["expected"]:
            counts["broken"] += 1
        elif b[key] == a["expected"]:
            counts["fixed"] += 1
        else:
            counts["both_wrong"] += 1
    return dict(changes=sum(counts.values()), **counts)


def intersection(rows):
    changed = {}
    for k in ("original", "reverse"):
        changed[k] = {
            a["id"][:-2]
            for a, b in zip(rows[::2], rows[1::2], strict=True)
            if a[k] != b[k]
        }
    left, right = changed.values()
    return {
        "pairs": len(rows) // 2,
        "original_only": len(left - right),
        "reverse_only": len(right - left),
        "both_orders": len(left & right),
        "neither": len(rows) // 2 - len(left | right),
    }


def study(name, model):
    original, reverse, info = predictions(name, model)
    rows = []
    for case in dataset():
        uid = case["id"]
        order = int(uid.split(":")[0]) % 2
        a, b = original[uid], reverse[uid]
        matched = 1 + int(case["state"] != order)
        first, second = (a, b) if matched == 1 else (b, a)
        rows.append(
            dict(
                model=name,
                id=uid,
                topic=case["topic"],
                state=case["state"],
                expected=case["expected"],
                original_position=matched,
                original=a,
                reverse=b,
                first=first,
                second=second,
            )
        )
    assert Counter(r["original_position"] for r in rows) == {1: 480, 2: 480}

    def split(key):
        return {
            str(v): by_position([r for r in rows if r[key] == v])
            for v in sorted({r[key] for r in rows})
        }

    topics = split("topic")
    delta = [s["first"] - s["second"] for s in topics.values()]
    assert len(delta) == 10 and all(s["n"] == 96 for s in topics.values())
    rng = Random(42)
    draws = sorted(
        100 * sum(rng.choices(delta, k=10)) / len(rows) for _ in range(10000)
    )
    info.update(by_position(rows))
    info.update(
        topics=topics,
        state=split("state"),
        action=split("expected"),
        batch=split("original_position"),
        topic_interval_pp=[round(draws[j], 4) for j in (249, 9749)],
        greeting={
            k: greeting(rows, k) for k in ("original", "reverse", "first", "second")
        },
    )
    state = info["state"]
    info["fixed_order"] = {
        "missing_first": state["0"]["first"] + state["1"]["second"],
        "known_first": state["0"]["second"] + state["1"]["first"],
    }
    info["handoff_misses"] = {
        k: 240 - info["action"]["escalate"][k]
        for k in ["first", "second", "original", "reverse"]
    }
    info["greeting_overlap"] = intersection(rows)
    return rows, info


def calculate():
    check_inputs()
    summary = {}
    table = []
    for name, model in [("general", main), ("coder", coder), ("granite", granite)]:
        rows, info = study(name, model)
        summary[name] = info
        table.extend(rows)
        print(name, info["first"], info["second"], info["flips"])
    return table, summary


if __name__ == "__main__":
    table, summary = calculate()
    with (here / "position.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=table[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    (here / "position.json").write_text(json.dumps(summary, indent=2) + "\n")

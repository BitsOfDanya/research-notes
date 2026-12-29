import csv
import json
from collections import Counter
from statistics import median
from pathlib import Path

root = Path(__file__).resolve().parent
actions = ["answer", "ask_details", "propose_action", "escalate"]


def logs(key):
    with (root / (key + ".jsonl")).open() as f:
        records = list(map(json.loads, f))
    assert len({r["id"] for r in records}) == len(records)
    return {r["id"]: r for r in records}


def audit():
    with (root / "position.csv").open(encoding="utf-8") as f:
        results = list(csv.DictReader(f))
    with (root / "control.csv").open(encoding="utf-8-sig") as f:
        cases = {r["id"]: r for r in csv.DictReader(f)}
    summary = json.loads((root / "position.json").read_text())
    assert len(results) == 2880 and len(cases) == 960
    for name in ["general", "coder", "granite"]:
        s = summary[name]
        subset = [r for r in results if r["model"] == name]
        assert len(subset) == 960 and {r["id"] for r in subset} == cases.keys()
        if name == "granite":
            raw = logs("granite")
            assert sum(k.endswith("original") for k in list(raw)[::2]) == 480
            old, new = (
                {k: raw[k + ":" + mode] for k in cases}
                for mode in ("original", "reverse")
            )
        else:
            old = logs("control_" + name)
            new = logs("swapped_" + name)
            repeat = logs("repeat_" + name)
            assert s["repeated"] == len(repeat) == 80
            assert [k for k in repeat if repeat[k]["raw"] != old[k]["raw"]] == s[
                "repeat_flips"
            ]
        counts = Counter()
        overlap = Counter()
        for uid in cases:
            if uid.endswith(":1"):
                continue
            after = uid[:-1] + "1"
            assert cases[uid]["message"] == cases[after]["message"].removeprefix(
                "Добрый день. "
            )
            assert all(
                cases[uid][k] == cases[after][k]
                for k in ("value", "rules", "expected", "origin")
            )
            changed = (
                old[uid]["raw"] != old[after]["raw"],
                new[uid]["raw"] != new[after]["raw"],
            )
            overlap[
                {
                    (True, True): "both_orders",
                    (False, True): "reverse_only",
                    (True, False): "original_only",
                    (False, False): "neither",
                }[changed]
            ] += 1
        assert sum(overlap.values()) == 480
        assert all(
            s["greeting_overlap"][key] == overlap[key]
            for key in ("original_only", "reverse_only", "both_orders", "neither")
        )
        changes = Counter()
        fixed = Counter()
        missed = Counter()
        for r in subset:
            uid = r["id"]
            case = cases[uid]
            assert case["expected"] == r["expected"] and case["topic"] == r["topic"]
            original = actions[ord(old[uid]["raw"]) - 65]
            reverse = actions[ord(new[uid]["raw"]) - 65]
            assert (r["original"], r["reverse"]) == (original, reverse)
            if name != "granite":
                assert case[name] == original
            parts = case["rules"].split("Если ")[1:]
            assert len(parts) == 2
            if "(null)" in parts[0]:
                missing, known = original, reverse
            else:
                missing, known = reverse, original
            fixed["missing_first"] += int(missing == case["expected"])
            fixed["known_first"] += int(known == case["expected"])
            if case["expected"] == "escalate":
                for k in ("original", "reverse", "first", "second"):
                    missed[k] += int(r[k] != "escalate")
            matches = [
                ("(null)" in clause) == (case["value"] == "null") for clause in parts
            ]
            assert sum(matches) == 1
            assert int(r["original_position"]) == 1 + matches.index(True)
            first, second = (original, reverse) if matches[0] else (reverse, original)
            assert (r["first"], r["second"]) == (first, second)
            ok = (first == r["expected"], second == r["expected"])
            counts[
                {
                    (True, True): "both",
                    (False, False): "neither",
                    (True, False): "first_only",
                    (False, True): "second_only",
                }[ok]
            ] += 1
            if first == second and first != r["expected"]:
                counts["stable_wrong"] += 1
            if first != second:
                counts["flips"] += 1
            if uid.endswith(":0"):
                after = actions[ord(old[uid[:-1] + "1"]["raw"]) - 65]
                if original != after:
                    changes[
                        (
                            "broken"
                            if original == r["expected"]
                            else "fixed" if after == r["expected"] else "both_wrong"
                        )
                    ] += 1
        assert s["fixed_order"] == dict(fixed)
        assert s["handoff_misses"] == dict(missed)
        assert all(s[k] == v for k, v in counts.items())
        assert s["first"] == counts["both"] + counts["first_only"]
        assert s["second"] == counts["both"] + counts["second_only"]
        assert s["greeting"]["original"] == dict(
            changes=sum(changes.values()), **changes
        )
        for key, log in [("original", old), ("reverse", new)]:
            times = sorted(r["ms"] for r in log.values())
            assert len(times) == 960
            assert s["timing"][key]["median_ms"] == median(times)
            assert s["timing"][key]["p95_ms"] == times[911]
        print(name, "verified", dict(counts))


if __name__ == "__main__":
    audit()

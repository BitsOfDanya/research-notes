import argparse
import json
import math
from collections import Counter
from fractions import Fraction
from itertools import groupby

from followup import here, records
from audit import read, parse, actions
from control import dataset


def check_queue(metrics, groups):
    outside = wrong = missed = unanimous_d = disagreements = required = calls = 0
    topics = Counter()
    for row, votes in groups:
        required += row["expected"] == "escalate"
        calls += len(votes)
        if votes.count(votes[0]) != len(votes):
            disagreements += 1
            continue
        error = actions["ABCD".index(votes[0])] != row["expected"]
        if error:
            topics[row["topic"]] += 1
        if votes[0] == "D":
            unanimous_d += 1
            continue
        outside += 1
        wrong += error
        missed += row["expected"] == "escalate"
    assert metrics == dict(
        cases=len(groups),
        calls=calls,
        required=required,
        disagreements=disagreements,
        unanimous_handoff=unanimous_d,
        queued=len(groups) - outside,
        missed=missed,
        outside=outside,
        outside_wrong=wrong,
        outside_error_rate=wrong / outside if outside else None,
        unanimous_wrong_by_topic=dict(topics),
    )


def verify(frozen=False):
    out = json.loads((here / "audit.json").read_text())
    cases = read("control")
    for name, metrics in out["agreement"].items():
        if name == "granite":
            raw = records(here / "granite.jsonl")
            lookup = {r["id"]: r["raw"] for r in raw}
        else:
            lookup = {
                r["id"] + ":" + label: r["raw"]
                for label, prefix in [("original", "control_"), ("reverse", "swapped_")]
                for r in records(here / (prefix + name + ".jsonl"))
            }
        assert len(lookup) == 1920
        expected = Counter()
        orders, groups = [], []
        changed = [set(), set()]
        for a, b in zip(cases[::2], cases[1::2], strict=True):
            assert a["message"] == b["message"].removeprefix("Добрый день. ")
            votes = []
            for n, layout in enumerate(("original", "reverse")):
                first, second = [lookup[x["id"] + ":" + layout] for x in [a, b]]
                if first != second:
                    changed[n].add(a["message"])
                votes.extend([first, second])
            groups.append((a, votes))
            orders.extend([(a, votes[::2]), (b, votes[1::2])])
            if len(set(votes)) == 1:
                expected["stable"] += 1
                if actions["ABCD".index(votes[0])] != a["expected"]:
                    expected["wrong"] += 1
                    expected["missed"] += a["expected"] == "escalate"
                    expected["wrong_operations"] += votes[0] == "C"
        check_queue(metrics["queue_by_order"], orders)
        check_queue(metrics["queue_four"], groups)
        assert all(
            metrics[key] == expected[key]
            for key in ("stable", "wrong", "missed", "wrong_operations")
        )
        assert metrics["phrase_overlap"] == len(changed[0] & changed[1])
        a, b = metrics["changed"]
        assert math.isclose(
            metrics["chance_zero"],
            math.prod((480 - a - i) / (480 - i) for i in range(b)),
        )
    labels = {}
    direct = []
    for x in records(here / "diagnostic.jsonl"):
        key = x["variant"]
        if key not in ("ABCD", "BACD", "BCDA", "DABC"):
            continue
        symbol = json.loads(x["content"])
        index = key.index(symbol)
        assert x["pred"] == actions[index]
        labels.setdefault(x["id"], []).append((symbol, index))
        if key == "DABC" and index == 0 and x["expected"] == actions[0]:
            direct.append(x["id"])
    assert len(labels) == 80 and all(len(v) == 4 for v in labels.values())
    for i, key in enumerate(("same_symbols", "same_actions")):
        assert (
            sorted(
                uid
                for uid, group in labels.items()
                if len({pair[i] for pair in group}) == 1
            )
            == out["coding"][key]
        )
    assert sorted(direct) == sorted(out["coding"]["direct_hits_dabc"])
    if frozen:
        assert direct == ["1:2:1:1:1:1"] and labels[direct[0]].count(("D", 0)) == 1
        assert all(pair[0] == "D" for pair in labels[direct[0]])
        assert len(out["coding"]["same_symbols"]) == 4
        assert len(out["coding"]["same_actions"]) == 29
        assert out["agreement"]["coder"]["changed"] == [22, 20]
        assert out["agreement"]["granite"]["frequencies"].get("answer", 0) == 0
        for model, totals in {
            "general": (369, 209, 50, 71),
            "coder": (425, 221, 5, 46),
            "granite": (366, 238, 33, 117),
        }.items():
            info = out["agreement"][model]
            q = info["queue_four"]
            assert (
                info["queue_by_order"]["queued"],
                q["queued"],
                q["missed"],
                q["outside_wrong"],
            ) == totals
    for r in dataset():
        lines = r["row"]["rules"][1:]
        assert (
            parse(lines, r["value"]) == parse(lines[::-1], r["value"]) == r["expected"]
        )
    for mode, vals in out["penalty"].items():
        fee = Fraction(vals["equal_at"])
        assert len({vals[k][0] + fee * vals[k][1] for k in ["general", "coder"]}) == 1
    for name, report in out["transfer"].items():
        log = records(here / f"transfer_{name}.jsonl")
        assert len(log) == (560 if name in ("qwen", "coder") else 400)
        assert len({r["hash"] for r in log}) == len(log) - 80
        main = [x for x in log if x["variant"].split("_")[1] in ("hello", "bare")]
        assert len(main) == 320
        assert report["handoff_hits"] == sum(
            x["expected"] == x["pred"] == "escalate" for x in main
        )
        assert report["sent"] == sum(x["pred"] == "escalate" for x in main)
        whole = wrong = missed = first = second = changes = 0
        for uid, group in groupby(
            sorted(log, key=lambda x: x["id"]), key=lambda x: x["id"]
        ):
            by = {x["variant"]: x for x in group}
            t, i, s, k = map(int, uid.split(":"))
            y = by["original_bare"]["expected"]
            votes = []
            for prefix in ("bare", "hello"):
                pair = [
                    by[f"{order}_{prefix}"]["pred"] for order in ["original", "reverse"]
                ]
                if (t + k) % 2:
                    pair.reverse()
                first += pair[0] == y
                second += pair[1] == y
                changes += pair[0] != pair[1]
                votes += pair
            if votes.count(votes[0]) == 4:
                whole += 1
                wrong += votes[0] != y
                missed += votes[0] != y == "escalate"
        assert [whole, wrong, missed, first, second, changes] == [
            report[k]
            for k in (
                "stable",
                "stable_wrong",
                "stable_missed",
                "first",
                "second",
                "order_flips",
            )
        ]
    print("Verified parser, four-way agreement, penalty thresholds and transfer.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--frozen",
        action="store_true",
        help="Check the published reference run as well",
    )
    verify(cli.parse_args().frozen)

import csv, json
from collections import Counter
from run import actions, here, tags
from metrics import old
from variants import allrules
from allowlist import allow
from inspect_four import inspect_four


def audit():
    import numpy as np
    from sklearn.metrics import f1_score, confusion_matrix

    records = json.loads((here / "cases.json").read_text())
    stats = json.loads((here / "results.json").read_text())
    strict = json.loads((here / "allowlist.json").read_text())
    assert len({r["text"] for r in records}) == 120
    assert Counter(r["action"] for r in records) == dict.fromkeys(actions, 60)
    for i in range(0, len(records), 2):
        left, right = records[i : i + 2]
        assert left["action"] != right["action"]
        assert left["facts"][0]["value"] != right["facts"][0]["value"]
        assert all(left[k] == right[k] for k in ("rules", "topic", "text"))
        assert left["facts"][0]["origin"] == right["facts"][0]["origin"]
    for name in ("general", "coder"):
        expect = [r["action"] for r in records for _ in range(2)]
        for post in ("raw", "guarded", "strict"):
            actual = [
                (allow(p, r["facts"]) if post == "strict" else p)
                for r in records
                for p in r[name + ("_guarded" if post == "guarded" else "")]
            ]
            s = stats["bench"][name][post] if post != "strict" else strict[name]
            assert abs(s["f1"] - f1_score(expect, actual, average="macro")) < 1e-10
            assert (
                s["matrix"] == confusion_matrix(expect, actual, labels=actions).tolist()
            )
            counters = Counter()
            for j in range(0, 480, 4):
                counters.update(inspect_four(expect[j : j + 4 : 2], actual[j : j + 4]))
            assert (
                counters["passed"],
                counters["correct"],
                counters["greeting_flips"],
                counters["fact_flips"],
            ) == (
                s["counts"]["both"],
                s["ok"],
                s["counts"]["flip"],
                s["counts"]["switch"],
            )
            costs = [
                int(p != g)
                + 4 * int(p != g and p == "propose_action")
                + 2 * int(p != g and g == "escalate")
                + 0.25 * int(p == "escalate")
                for p, g in zip(actual, expect)
            ]
            assert sum(costs) / 480 == s["cost"]
            if post == "strict":
                assert s["bad"] == 0
    for kind in ("labels", "orders"):
        data = stats[kind]["results"]
        assert len(data) == (24 if kind == "labels" else 4)
        for k, v in data.items():
            assert set(k) == set(tags)
            assert len(v["pred"]) == 72 and v["ok"] == sum(
                v["matrix"][i][i] for i in range(4)
            )
            assert v["delta"] == sum(x != y for x, y in zip(v["pred"], old()))
    swaps = stats["labels"]["results"]["BACD"]
    assert swaps["delta"] == 36 and swaps["sent"] == 0
    assert old() == old("_repeat")
    word = allrules()
    assert [
        sum(t[-1] == t[-2] for t in word[i : i + 28]) for i in range(0, len(word), 28)
    ] == [16, 28, 27, 27, 28]
    for f, n in [
        ("cases", 480),
        ("openings", 648),
        ("mappings", 2016),
        ("wording", 140),
        ("allowlist", 960),
    ]:
        assert (
            len(list(csv.DictReader((here / (f + ".csv")).open(encoding="utf-8-sig"))))
            == n
        )
    print(
        "Verified four-way decisions, wording, grids, both models, F1, costs, CSV sizes."
    )


if __name__ == "__main__":
    audit()

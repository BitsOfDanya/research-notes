from run import actions, main, tags
from bench import prefixes
from cross import samples
from wording import rules, more
from crossover import evaluate, table, checked


def allrules():
    records = evaluate()
    lookup = checked("wording", more(), main)
    for k, rule in enumerate(rules[2:], 2):
        for i, r in enumerate(samples):
            for h, prefix in enumerate(prefixes[:2]):
                records.append(
                    [
                        k,
                        i // 2,
                        rule,
                        r["text"],
                        r["facts"][0]["value"],
                        h,
                        r["action"],
                        lookup[f"{k}:{i}:{h}"],
                    ]
                )
    return records


if __name__ == "__main__":
    rows = allrules()
    table(
        "wording.csv",
        [
            "rule_id",
            "case_id",
            "rule",
            "text",
            "day",
            "greeting",
            "expected",
            "predicted",
        ],
        rows,
    )
    for k, rule in enumerate(rules):
        s = rows[k * 28 : k * 28 + 28]
        letters = [
            "".join(tags[actions.index(r[-1])] for r in s[i : i + 4])
            for i in range(0, 28, 4)
        ]
        print(k, rule, letters, letters.count("CCDD"), sum(r[-1] == r[-2] for r in s))

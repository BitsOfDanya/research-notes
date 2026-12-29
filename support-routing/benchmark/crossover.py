import json
from run import actions, here, main, query, tags
from bench import prefixes
from cross import crossed, new, pilot, samples
from metrics import checked, table


def evaluate():
    other = checked("cross", crossed(), main)
    initial = {
        x["input"]: x["pred"]
        for x in map(
            json.loads,
            (here.parent / "pilot" / "qwen_fresh.jsonl").read_text().splitlines(),
        )
    }
    logged = {
        x["id"]: x["pred"]
        for x in map(json.loads, (here / "general.jsonl").read_text().splitlines())
    }
    records = []
    for k, rule in enumerate([pilot[0]["rules"], new[0]["rules"]]):
        for i, r in enumerate(samples):
            for h, p in enumerate(prefixes[:2]):
                if r["rules"] != rule:
                    pred = other[f"{k}:{i}:{h}"]
                elif k:
                    pred = logged[f'fact:{r["id"]}:{h}']
                else:
                    pred = initial[query(r, p)]
                records.append(
                    [
                        k,
                        i // 2,
                        rule[0],
                        r["text"],
                        r["facts"][0]["value"],
                        h,
                        r["action"],
                        pred,
                    ]
                )
    assert len(records) == 56
    return records


if __name__ == "__main__":
    data = evaluate()
    table(
        "crossed.csv",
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
        data,
    )
    for i in range(0, 56, 4):
        print(
            data[i][0],
            data[i][3],
            "".join(tags[actions.index(r[-1])] for r in data[i : i + 4]),
        )

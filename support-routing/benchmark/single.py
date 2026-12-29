from control import dataset
from followup import diagnostic, run
from run import query, hello


def single():
    cases = {row["id"]: row for row in dataset()}
    for uid, mode, y, key, body in diagnostic():
        if mode != "ABCD":
            continue
        case = cases[uid]
        row = case["row"]
        shared, *conditions = row["rules"]
        (line,) = [s for s in conditions if ("(null)" in s) == (case["value"] is None)]
        sample = {**row, "rules": [shared, line]}
        body["messages"][1]["content"] = query(
            sample, hello if case["greeting"] else ""
        )
        yield uid, "single", y, key, body


if __name__ == "__main__":
    run("single", single())

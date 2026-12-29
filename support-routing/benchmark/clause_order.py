import json
from control import dataset, plan
from metrics import checked
from run import main, coder, here, series, query


def reverse(row):
    common, first, second = row["rules"]
    return {**row, "rules": [common, second, first]}


def swapped():
    for uid, row, prefix, key, order in plan():
        other = reverse(row)
        assert reverse(other) == row and row != other
        yield uid, other, prefix, key, order


def repeats():
    for uid, row, prefix, key, order in plan():
        t, i, q, s, k, h = map(int, uid.split(":"))
        if q == (t + i + k) % 3 and s == (i + k) % 2 and h == (t + i) % 2:
            yield uid, row, prefix, key, order


def check_inputs():
    rows = list(dataset())
    assert rows == json.loads((here / "control.json").read_text())
    assert len(list(repeats())) == 80
    inputs = set()
    for a, b in zip(plan(), swapped(), strict=True):
        assert a[0] == b[0] and a[2:] == b[2:]
        assert a[1] == reverse(b[1])
        for _, row, p, _, _ in (a, b):
            inputs.add(query(row, p))
    assert len(inputs) == 1920


if __name__ == "__main__":
    check_inputs()
    for name, model in (("general", main), ("coder", coder)):
        checked("control_" + name, plan(), model)
        series("swapped_" + name, model, swapped())
        series("repeat_" + name, model, repeats())

import csv
from decimal import Decimal as D
from fractions import Fraction
from analysis import B, data, rows, usd
from itertools import permutations

source = "https://arxiv.org/pdf/2612.02506"


def read(path):
    with (B / path).open() as f:
        return list(csv.DictReader(f))


def export(name, head, lines):
    with (data / name).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head.split())
        w.writerows(lines)


def validate():
    m = read("experiment/matrix.csv")
    orig = read("experiment/results.csv")
    more = read("experiment/fallback.csv")
    assert (
        len(m)
        == len(set((r["vue"], r["case"], r["mode"], r["handler"]) for r in m))
        == 54
    )
    assert [{k: r[k] for k in orig[0]} for r in m if r["handler"] == "default"] == orig
    for r in m:
        assert int(r["seen"]) == int(r["handler"] == "log" and r["case"] != "ok")
        reject = (
            r["case"] == "setup"
            and r["vue"] != "3.5.43"
            and r["mode"] != "production"
            and r["handler"] == "default"
        )
        assert (r["promise"] == "reject") == reject
        assert r["value"] == (
            "offline" if reject else "<!---->" if r["case"] == "setup" else "<p>OK</p>"
        )
    assert (
        len(more)
        == len(set((r["mode"], r["local"], r["log"], r["fail"]) for r in more))
        == 16
    )
    for r in more:
        assert int(r["count"]) == int(r["fail"] == "true")
        assert (
            r["html"]
            == ("<p>Price unavailable</p>" if r["fail"] == "true" else "<p>0</p>")
        ) == (r["ok"] == "true")
    assert sum(r["ok"] == "true" for r in more) == 14
    print("Vue: 54+16 configurations checked, original 27 reproduced")


def retries():
    tasks = 50
    accepted = rows[0]["strict"]
    any_ok, all_ok = 20, 6
    two = accepted - any_ok - 2 * all_ok
    counts = [tasks - any_ok, any_ok - all_ok - two, two, all_ok]
    assert counts == [30, 7, 7, 6]

    previous = Fraction(0)
    for i in range(1, 4):
        solved = sum(
            Fraction(
                count * sum(any(x[:i]) for x in permutations([1] * k + [0] * (3 - k))),
                6,
            )
            for k, count in enumerate(counts)
        )
        gain = solved - previous
        tries = tasks - previous
        yield i, float(tries), float(gain), float(solved), float(tries / gain)
        previous = solved


setups = [
    ("baseline", 33, 16, 54, 32),
    ("C8", 38, 22, 67, 44),
    ("E2", 44, 31, 64, 81),
    ("E4", 42, 34, 67, 84),
]


def price(r, cents):
    return D(70) * (D(r[4]) + D(cents)) / D(100) / r[2]


if __name__ == "__main__":
    validate()
    assert sum([144, 11, 33, -10]) == 178
    print("Independent approximation", 50 * (1 - (1 - 39 / 150) ** 3))
    print(list(retries()))
    export(
        "retries.csv",
        "round expected_calls incremental_tasks solved_tasks calls_per_extra_task",
        retries(),
    )
    export(
        "setups.csv",
        "setup solved_of_70 accepted_of_70 trustworthy_of_70 cents_per_run usd_per_accepted_alone usd_per_accepted_scenario",
        [(*r, usd(price(r, 0)), usd(price(r, 89))) for r in setups],
    )
    export(
        "prices.csv",
        "check_cents baseline C8 E2 E4",
        [[j] + [usd(price(r, j)) for r in setups] for j in range(101)],
    )
    export(
        "per_model.csv",
        "model solved_percent strict_of_150 soft_of_150 median_minutes mean_usd strict_cost soft_cost",
        [
            (
                r["model"],
                s,
                r["strict"],
                r["minor_allowed"],
                mins,
                r["mean_agent_usd"],
                usd(150 * r["mean_agent_usd"] / r["strict"]),
                usd(150 * r["mean_agent_usd"] / r["minor_allowed"]),
            )
            for r, s, mins in zip(
                rows, [55, 35, 40, 47, 47, 43], [2.9, 1.6, 3.0, 1.0, 0.9, 1.2]
            )
        ],
    )
    for r in setups:
        print(r[0], price(r, 0), price(r, 89))
    for x, y in [(0, 3), (1, 3)]:
        a, b = setups[x], setups[y]
        print(
            "Break-even, cents", a[0], b[0], (a[2] * b[4] - b[2] * a[4]) / (b[2] - a[2])
        )

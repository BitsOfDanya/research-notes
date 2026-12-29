from decimal import Decimal as D, ROUND_HALF_UP
import csv, json
from pathlib import Path

B = Path(__file__).resolve().parent
data = B / "data"
summary = json.loads((data / "summary.json").read_text(), parse_float=D)
with (data / "inputs.csv").open() as file:
    rows = list(csv.DictReader(file))
for x in rows:
    for col in ["attempts", "strict", "minor_allowed"]:
        x[col] = int(x[col])
    x["mean_agent_usd"] = D(x["mean_agent_usd"])
    assert 0 <= x["strict"] <= x["minor_allowed"] <= x["attempts"]
n = sum(x["attempts"] for x in rows)
strict = sum(x["strict"] for x in rows)
minor = sum(x["minor_allowed"] for x in rows) - strict
solved = summary["solved"]
checked = solved - summary["failed_code_checks_after_tests"]
assert n == 900 and strict == summary["strict"] and minor == summary["minor"]
assert checked == summary["rework"] + minor + strict
agent = sum(x["mean_agent_usd"] * x["attempts"] for x in rows)
unit = summary["mean_judging_usd"]
judges = unit * n


def cost(gate=False, price=unit):

    return agent + (checked if gate else n) * price


def usd(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


if __name__ == "__main__":
    print("Попытки / тесты / проверки / без замечаний", n, solved, checked, strict)
    print(
        "Строгий порог, мягкий порог среди прошедших тесты",
        strict / solved,
        (strict + minor) / solved,
    )
    print(
        "Агенты, судьи, отношение, доля судей",
        agent,
        judges,
        judges / agent,
        judges / cost(),
    )
    print("Сценарий, экономия", cost(True), cost() - cost(True))
    print(
        "Разница в баллах Uber",
        summary["uber_go_gpt_6_3_astra"]["max"]
        - summary["uber_go_gpt_6_3_astra"]["high"],
    )
    with (data / "scenarios.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "judge_policy",
                "review_threshold",
                "agent_usd",
                "judge_usd",
                "total_usd",
                "accepted_attempts",
                "usd_per_accepted",
            ]
        )
        for gate in [False, True]:
            for label, k in [("strict", strict), ("minor_allowed", strict + minor)]:
                w.writerow(
                    [
                        "after_checks" if gate else "all",
                        label,
                        agent,
                        cost(gate) - agent,
                        cost(gate),
                        k,
                        usd(cost(gate) / k),
                    ]
                )

from math import comb
from fractions import Fraction

excluded = n - checked


def hit(k, d):

    assert 0 <= d <= excluded and 0 <= k <= excluded
    return 1 - Fraction(comb(excluded - d, k), comb(excluded, k))


def required(d):
    return next(k for k in range(excluded + 1) if hit(k, d) >= Fraction(95, 100))


if __name__ == "__main__":
    with (data / "audit.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "hypothetical_bad_reports",
                "sample_size",
                "p_at_least_one",
                "assumed_total_usd",
            ]
        )
        for d in (1, 5, 10, 25, 50):
            for k in range(excluded + 1):
                w.writerow([d, k, round(float(hit(k, d)), 9), cost(True) + unit * k])
            print(
                d,
                "из 532, шанс при 53 проверках",
                round(float(hit(53, d)), 4),
                "для 95%",
                required(d),
            )

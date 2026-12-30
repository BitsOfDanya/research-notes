from collections import defaultdict
from pathlib import Path
import csv, json

root = Path(__file__).resolve().parent
D = "escalate"


def evaluate(votes, policy):
    for j, a in enumerate(votes, 1):
        if a == D or (policy == "disagree" and a != votes[0]):
            return D, j
    return votes[0], len(votes)


def simulate():
    groups = defaultdict(lambda: defaultdict(dict))
    with (root.parent / "benchmark" / "position.csv").open(
        encoding="utf-8-sig"
    ) as source:
        for r in csv.DictReader(source):
            uid, h = r["id"].rsplit(":", 1)
            g = groups[r["model"]][uid]
            assert h not in g
            g[h] = r
    return score(groups, 480)


def transfer():
    groups = defaultdict(lambda: defaultdict(dict))
    for k, model in dict(
        qwen="general", coder="coder", ibm="granite", llama="llama"
    ).items():
        for r in map(
            json.loads,
            (root.parent / "benchmark" / f"transfer_{k}.jsonl")
            .read_text()
            .splitlines(),
        ):
            order, opening = r["variant"].split("_")
            if opening not in {"bare", "hello"}:
                continue
            g = groups[model][r["id"]].setdefault(
                str(int(opening == "hello")), dict(expected=r["expected"])
            )
            assert g["expected"] == r["expected"] and order not in g
            g[order] = r["pred"]
    return score(groups, 80)


def score(groups, total):
    totals = []
    for model, batch in groups.items():
        assert len(batch) == total
        for size, policy in [
            (1, "disagree"),
            (2, "disagree"),
            (4, "disagree"),
            (4, "any_d"),
        ]:
            sent = missed = wrong = early = extra = needed = 0
            for g in batch.values():
                y = g["0"]["expected"]
                assert y == g["1"]["expected"]
                seq = [g[k][v] for k in "01" for v in ["original", "reverse"]][:size]
                pred, n = evaluate(seq, policy)
                expected_route = D in seq or (
                    policy == "disagree" and len(set(seq)) > 1
                )
                assert pred == (D if expected_route else seq[0])
                early += n
                sent += pred == D
                needed += y == D
                missed += pred != D == y
                extra += pred == D != y
                wrong += pred != D and pred != y
            assert needed == total // 4 and sent == needed - missed + extra
            totals.append(
                dict(
                    cases=total,
                    model=model,
                    size=size,
                    policy=policy,
                    queued=sent,
                    missed=missed,
                    extra=extra,
                    wrong_outside=wrong,
                    full_calls=size * len(batch),
                    early_calls=early,
                )
            )
    return totals


if __name__ == "__main__":
    out = simulate() + transfer()
    with (root / "queue.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=out[0])
        writer.writeheader()
        writer.writerows(out)

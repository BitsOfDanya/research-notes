from collections import Counter
from csv import DictReader
from fractions import Fraction
from itertools import permutations
from pathlib import Path


def triple(row, prefix):
    return tuple(sorted(int(row[f"{prefix}_{side}"]) for side in "abc"))


def hits(actual, predicted):
    return sum(sum(a) == sum(b) for a, b in zip(actual, predicted, strict=True))


def main():
    with Path(__file__).with_name("rolls.csv").open() as stream:
        rows = list(DictReader(stream))
    actual = [triple(row, "die") for row in rows]
    predicted = [triple(row, "guess") for row in rows]
    assert len(actual) == 6 and all(1 <= x <= 6 for d in actual + predicted for x in d)
    exact = sum(a == b for a, b in zip(actual, predicted, strict=True))
    observed = hits(actual, predicted)
    counts = Counter(hits(actual, order) for order in permutations(predicted))
    total = sum(counts.values())
    tail = Fraction(sum(n for score, n in counts.items() if score >= observed), total)
    assert (exact, observed, total) == (0, 2, 720)
    print("Exact triples", exact, "Totals", observed)
    print("Most frequent guess", Counter(predicted).most_common(1))
    print("Hits by permutation", dict(sorted(counts.items())))
    print("Fraction at least as high", tail)


if __name__ == "__main__":
    main()

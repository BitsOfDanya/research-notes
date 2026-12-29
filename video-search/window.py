import csv
from decimal import Decimal
from pathlib import Path


def changes(rows):
    first, last = sorted(rows, key=lambda r: int(r["narration_candidates"]))
    for column in ("youcook2_recall_at_10", "crosstask_average_recall"):
        yield column, Decimal(last[column]) - Decimal(first[column])


def playback_start(action_time, lead):
    if action_time < 0 or lead < 0:
        raise ValueError("Timestamps and lead time must be nonnegative")
    return max(0, action_time - lead)


if __name__ == "__main__":
    with Path(__file__).with_name("window.csv").open() as stream:
        deltas = dict(changes(csv.DictReader(stream)))
    assert list(deltas.values()) == [Decimal("1.4"), Decimal("-3.1")]
    for column, delta in deltas.items():
        print(column, f"{delta:+} pp")
    assert playback_start(18, 2) == 16 and playback_start(1, 2) == 0

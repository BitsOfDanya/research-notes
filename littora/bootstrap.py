import csv
from pathlib import Path
import numpy as np


def score(tp, fp, positive):
    return 2 * tp / (positive + tp + fp)


def main():
    folder = Path(__file__).parent
    with (folder / "area.csv").open() as f:
        metrics = list(csv.DictReader(f))
    with (folder / "scenes.csv").open() as f:
        rows = list(csv.DictReader(f))
    keys = {
        (int(r["scene"]), int(r["min_size"])): [
            int(r[x]) for x in ["tp", "fp", "positive_pixels"]
        ]
        for r in rows
    }
    assert len(rows) == len(keys) == 26
    counts = np.array([[keys[s, k] for k in (1, 2)] for s in range(1, 14)])
    for r in metrics:
        tp, fp, positive = (int(r[key]) for key in ["tp", "fp", "positive_pixels"])
        assert positive == tp + int(r["fn"])
        assert abs(score(tp, fp, positive) - float(r["f1"])) < 1e-6
        k = int(r["min_size"])
        if k <= 2:
            assert list(counts[:, k - 1].sum(axis=0)) == [tp, fp, positive]
    f1 = score(*counts.sum(axis=0).T)
    sample = np.random.default_rng(42).integers(
        0, len(counts), size=(10000, len(counts))
    )
    values = score(*counts[sample].sum(axis=1).transpose(2, 0, 1))
    delta = values[:, 1] - values[:, 0]
    print("F1 by size", f1, "difference", f1[1] - f1[0])
    print("Paired scene bootstrap, 95% interval", np.quantile(delta, [0.025, 0.975]))


if __name__ == "__main__":
    main()

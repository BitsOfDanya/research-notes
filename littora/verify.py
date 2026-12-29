from pathlib import Path
import sys, json
import numpy as np

src = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "Littora"
pred = src / "reports/predictions/detector"
metrics = src / "reports/metrics/detector"
ref = np.load(pred / "reference/test.npz")
y = ref["labels"]
scenes = np.unique(ref["scenes"])
assert len(scenes) == 13 and len(y) == 312 and (y > 0).sum() == 180209
for name in ("lgbm_pixel__marida_l2a__common", "raunet__marida_mixed__common"):
    model = np.load(pred / name / "test.npz")
    assert np.array_equal(model["patches"], ref["patches"])
    p = model["mask"].astype(bool)
    tp, fp, fn = p & (y == 1), p & (y > 1), ~p & (y == 1)
    report = json.loads((metrics / (name + ".json")).read_text())["test"]
    T, F, N = [int(mask.sum()) for mask in (tp, fp, fn)]
    assert (T, F, N) == tuple(report[k] for k in ("tp", "fp", "fn"))
    print(name, T, F, N)
    for key, observed in dict(
        precision=T / (T + F),
        recall=T / (T + N),
        iou=T / (T + F + N),
        f1=2 * T / (2 * T + F + N),
    ).items():
        assert abs(report[key] - observed) < 1e-6
        print(key, round(observed, 4))
assert int((p & (y == 0)).sum()) == 5680
missed = sorted(int(fn[ref["scenes"] == s].sum()) for s in scenes)
assert missed == [0] * 11 + [4, 5]
assert (int((fp & (y == 5)).sum()), int((fp & (y == 12)).sum())) == (24, 14)
assert np.sum(y == 4) == 8 and (fp & (y == 4)).sum() == 8
plp = json.loads((metrics / "external/plp.json").read_text())["targets"]


def counts(rows):
    return (
        len(rows),
        sum(r["detected"] for r in rows),
        sum(r["zone_detected"] for r in rows),
    )


rows = [r for r in plp if r["usable"] and r["role"] in ("plastic", "mixed")]
assert counts(rows) == (37, 6, 4)
assert len({r["date"] for r in rows}) == 27
assert counts([r for r in rows if r["size_m"] < 10]) == (14, 0, 0)
assert counts([r for r in rows if r["size_m"] >= 20]) == (22, 5, 3)
assert counts([r for r in rows if r["role"] == "plastic"]) == (30, 4, 2)
assert counts([r for r in rows if r["role"] == "mixed"]) == (7, 2, 2)
print("PLP", counts(rows), "OK")

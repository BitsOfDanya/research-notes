import csv, json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label

base = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "Littora"
out = Path(__file__).resolve().parent
name = "raunet__marida_mixed__common"
pred = base / "reports/predictions/detector"
metrics = base / "reports/metrics/detector"
ref = json.loads((metrics / (name + ".json")).read_text())
plp = json.loads((metrics / "external/plp.json").read_text())
targets = [
    t for t in plp["targets"] if t["usable"] and t["role"] in ("plastic", "mixed")
]
bg = [r for r in plp["backgrounds"] if r["cloud_share"] <= 0.2]
assert len(targets) == 37 and len(bg) == 27
assert all(
    (t["zone_pixels"] >= 2) == t["zone_detected"]
    and (t["zone_pixels"] >= 1) == t["detected"]
    for t in targets
)
sizes = [1, 2, 3, 4, 5]
val = {
    c["min_pixels"]: c["val_f1"]
    for c in ref["postprocessing"]["search"]
    if not c["scl"] and c["ship_veto"] is None
}
assert max(val, key=val.get) == 2
print("Val from model report", val)


def count(mask, y):
    components = []
    for a, b in zip(mask, y):
        groups, n = label(a, structure=np.ones((3, 3), bool))
        if not n:
            continue

        def hist(sel):
            return np.bincount(groups[sel], minlength=n + 1)[1:]

        components.append(
            np.stack([hist(a), hist(b == 1), hist(b > 1), hist(b == 0)], axis=1)
        )
    return np.concatenate(components)


rows = []
for split in ["test"]:
    truth = np.load(pred / "reference" / (split + ".npz"))
    predictions = np.load(pred / name / (split + ".npz"))
    assert np.array_equal(truth["patches"], predictions["patches"])
    y = truth["labels"]
    p = predictions["mask"].astype(bool)
    comps = count(p, y)
    assert np.all(comps[:, 0] == comps[:, 1:].sum(axis=1))
    pos = int((y == 1).sum())
    for k in sizes:
        kept = comps[comps[:, 0] >= k]
        pix, tp, fp, unk = map(int, kept.sum(axis=0))
        fn = pos - tp
        f1 = 2 * tp / (2 * tp + fp + fn)
        if k == 1:
            assert abs(f1 - ref[split]["f1"]) < 1e-7
        if k == 2 and split == "test":
            assert abs(f1 - ref["postprocessing"]["test"]["f1"]) < 1e-7
        row = dict(
            split=split,
            min_size=k,
            components=len(kept),
            all_unknown=int((kept[:, 0] == kept[:, 3]).sum()),
            positive_pixels=pos,
            tp=tp,
            fp=fp,
            fn=fn,
            unknown=unk,
            precision=round(tp / (tp + fp), 6),
            recall=round(tp / pos, 6),
            f1=round(f1, 6),
        )
        rows.append(row)
        print(split, k, len(kept), tp, fp, fn, round(f1, 4))
with (out / "area.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
for k in [1, 2]:
    key = "window_alarm_clusters" if k == 1 else "window_zones"
    hit = [r for r in targets if r["zone_pixels"] >= k]
    print(
        "PLP",
        k,
        len(hit),
        sum(r[key] for r in bg),
        sum(r["window_water_km2"] for r in bg),
        [r["date"] for r in bg if r[key]],
    )
    assert (len(hit), sum(r[key] for r in bg)) == ((6, 19) if k == 1 else (4, 9))
print(
    "Lost under filter",
    [(r["material"], r["date"]) for r in targets if r["zone_pixels"] == 1],
)
print(
    "only one pixel on labelled background",
    int(((comps[:, 0] == 1) & (comps[:, 2] == 1)).sum()),
)


by_scene = []
for scene in np.unique(truth["scenes"]):
    idx = truth["scenes"] == scene
    sub = count(p[idx], y[idx])
    npos = int((y[idx] == 1).sum())
    by_scene.append([[*sub[sub[:, 0] >= k, 1:3].sum(axis=0), npos] for k in [1, 2]])
mat = np.asarray(by_scene)
assert len(mat) == 13
with (out / "scenes.csv").open("w", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["scene", "min_size", "tp", "fp", "positive_pixels"])
    for scene_no, group in enumerate(mat, 1):
        for minimum, counts in enumerate(group, 1):
            writer.writerow([scene_no, minimum, *counts])
rng = np.random.default_rng(42)
draws = rng.integers(0, len(mat), size=(10000, len(mat)))
tp, fp, pos = mat[draws].sum(axis=1).transpose(2, 0, 1)
f1 = 2 * tp / (pos + tp + fp)
delta = f1[:, 1] - f1[:, 0]
print("paired differences", np.quantile(delta, [0.025, 0.975]), "mean", delta.mean())

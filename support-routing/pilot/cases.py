from pathlib import Path
import json
from collections import defaultdict
import pyarrow.parquet as pq

root = Path(__file__).resolve().parent
prefix = "Добрый день. "


def dataset(split):
    return pq.read_table(root.parent / (split + ".parquet")).to_pylist()


def cases(split):
    groups = defaultdict(list)
    for row in dataset(split):
        groups[json.loads(row["metadata_json"])["scenario_group_id"]].append(row)
    result = []
    for i, group in enumerate(groups.values(), 1):
        assert (
            len(group) == 3
            and len(
                {
                    (r["action"], r["category"], r["facts_json"], r["policies_json"])
                    for r in group
                }
            )
            == 1
        )
        row = next(r for r in group if r["sentiment"] == "neutral")
        assert row["message"].startswith(prefix)
        result.append(
            dict(
                id=i,
                text=row["message"][len(prefix) :],
                action=row["action"],
                category=row["category"],
                facts=[
                    {k: v for k, v in f.items() if k != "id"}
                    for f in json.loads(row["facts_json"])
                ],
                rules=[p["text"] for p in json.loads(row["policies_json"])],
            )
        )
    return result


if __name__ == "__main__":
    (root / "val_pairs.json").write_text(
        json.dumps(cases("validation"), ensure_ascii=False, indent=2)
    )
    records = cases("test")
    assert len(records) == 36 and len({r["text"] for r in records}) == 22
    (root / "pairs.json").write_text(json.dumps(records, ensure_ascii=False, indent=2))

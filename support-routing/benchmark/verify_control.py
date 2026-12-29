import json, csv, hashlib, io, contextlib
from collections import defaultdict
from pathlib import Path
from sklearn.metrics import confusion_matrix, f1_score
import reproduce_control as rc

root = Path(__file__).resolve().parent
actions = ["answer", "ask_details", "propose_action", "escalate"]


def verify():
    data = list(csv.DictReader((root / "control.csv").open(encoding="utf-8-sig")))
    metrics = json.loads((root / "control_results.json").read_text())["control"]
    assert len(data) == len(set(r["id"] for r in data)) == 960
    assert len({r["rules"] for r in data}) == 40
    assert len({r["message"] for r in data}) == 60
    gold = [r["expected"] for r in data]
    for name in ["general", "coder", "python"]:
        pred = [r[name] for r in data]
        m = metrics[name]
        by_branch = [0, 0]
        totals = [0, 0]
        for r in data:
            missing_first = r["rules"].index("(null)") < r["rules"].index("указано ")
            position = int(missing_first != (r["value"] == "null"))
            totals[position] += 1
            by_branch[position] += int(r[name] == r["expected"])
        assert totals == [480, 480] and by_branch == m["by_branch"]
        assert confusion_matrix(gold, pred, labels=actions).tolist() == m["matrix"]
        assert abs(f1_score(gold, pred, average="macro") - m["f1"]) < 1e-9
        assert sum(r["expected"] == r[name] for r in data) == m["ok"]
        groups = defaultdict(list)
        for r in data:
            groups[(r["topic"], r["origin"], r["value"], r["message"])].append(r)
            assert r["python"] == (
                "ask_details"
                if r["value"] == "null"
                else "escalate" if r["origin"] == "user_report" else "propose_action"
            )
        assert len(groups) == 240
        assert all(
            sorted(r["expected"] for r in g) == sorted(actions) for g in groups.values()
        )
        assert (
            sum(all(r["expected"] == r[name] for r in g) for g in groups.values())
            == m["policy4"]
        )
        for mask, k in [(1, "greeting"), (2, "state"), (4, "origin")]:
            assert (
                sum(pred[i] != pred[i ^ mask] for i in range(960))
                == 2 * m[k + "_flips"]
            )
            assert (
                sum(
                    pred[i] == gold[i] and pred[i ^ mask] == gold[i ^ mask]
                    for i in range(960)
                )
                == 2 * m[k + "_ok"]
            )
        assert sum(pred[i] == gold[i ^ 2] for i in range(960)) == m["other_branch"]
        assert (
            sum(pred[i : i + 4] == gold[i : i + 4] for i in range(0, 960, 4))
            == m["fact4"]
        )
        if name == "python":
            continue
        logs = list(
            map(
                json.loads,
                (root / ("control_" + name + ".jsonl")).read_text().splitlines(),
            )
        )
        assert [l["id"] for l in logs] == [r["id"] for r in data]
        assert [actions["ABCD".index(l["raw"])] for l in logs] == pred
        assert [actions["ABCD".index(g)] for _, g, _ in rc.samples()] == gold
        it = iter(logs)

        def replay(req, timeout):
            record = next(it)
            assert (
                hashlib.sha256(
                    json.dumps(json.loads(req.data), sort_keys=True).encode()
                ).hexdigest()
                == record["hash"]
            )
            return io.StringIO(
                json.dumps({"message": {"content": json.dumps(record["raw"])}})
            )

        real = rc.urlopen
        try:
            rc.urlopen = replay
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc.evaluate(logs[0]["model"])
            assert next(it, None) is None
            assert list(map(int, buf.getvalue().split()[1:])) == [
                m[k] for k in ["ok", "policy4", "fact4", "greeting_flips"]
            ]
            print(buf.getvalue().strip())
        finally:
            rc.urlopen = real


if __name__ == "__main__":
    verify()

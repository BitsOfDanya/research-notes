import json
from run import here, main, series, tags
from bench import make, prefixes

pilot = json.loads((here.parent / "pilot" / "fresh.json").read_text())[14:16]
new = [r for r in make() if r["topic"] == "days_since_change"]
assert len(new) == 12
assert all(
    r["facts"] == pilot[i % 2]["facts"] and r["action"] == pilot[i % 2]["action"]
    for i, r in enumerate(new)
)
samples = pilot + new


def crossed():
    for k, rule in enumerate([pilot[0]["rules"], new[0]["rules"]]):
        for i, r in enumerate(samples):
            if r["rules"] == rule:
                continue
            for h, p in enumerate(prefixes[:2]):
                yield f"{k}:{i}:{h}", dict(r, rules=rule), p, tags, tags


if __name__ == "__main__":
    series("cross", main, crossed())

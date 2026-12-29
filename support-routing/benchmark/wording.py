from run import main, series, tags
from cross import new, pilot, samples
from bench import prefixes

p = pilot[0]["rules"][0]
q = new[0]["rules"][0]


def split(rule):
    a, b = rule.split(". ")
    return a + ". ", b


x, y = split(p)
z, w = split(q)
rules = [p, q, p.replace("этого срока", "7 дней"), x + w, z + y]
assert len(set(rules)) == 5


def more():
    for k, rule in enumerate(rules[2:], 2):
        for i, r in enumerate(samples):
            for h, prefix in enumerate(prefixes[:2]):
                yield f"{k}:{i}:{h}", dict(r, rules=[rule]), prefix, tags, tags


if __name__ == "__main__":
    series("wording", main, more())

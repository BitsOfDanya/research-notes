import hashlib
import json
from random import Random
from sys import argv

from control import dataset
from run import actions, api, coder, hello, here, instruction, main, query, tags

models = {"ibm": "granite3.3:2b", "qwen": main, "coder": coder, "llama": "llama3.1:8b"}


def payload(model, user, system, enum):
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "options": {"temperature": 0, "seed": 42, "num_predict": 8, "num_ctx": 2048},
        "stream": False,
    }
    if enum:
        body["format"] = {"type": "string", "enum": list(enum)}
    return body


def diagnostic():
    model = models["ibm"]
    for r in dataset():
        t, i, q, s, k, h = map(int, r["id"].split(":"))
        if q != (t + i + k) % 3 or s != (i + k) % 2 or h != (t + i) % 2:
            continue
        user = query(r["row"], hello if h else "")
        for variant in [
            "ABCD",
            "BACD",
            "BCDA",
            "DABC",
            "order",
            "enum",
            "names",
            "free",
            "copy",
        ]:
            key = variant if len(variant) == 4 and variant.isupper() else tags
            system = instruction(
                key, "BCDA" if variant == "order" else tags, variant == "names"
            )
            enum = {"names": actions, "free": None, "enum": "DCBA"}.get(variant, tags)
            text = user
            if variant == "copy":
                text = "Верни букву " + tags[actions.index(r["expected"])] + "."
            yield r["id"], variant, r["expected"], key, payload(
                model, text, system, enum
            )


def shuffled(plan):
    jobs = list(plan)
    Random(2718).shuffle(jobs)
    return jobs


def signature(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def decode(text, key, variant):
    try:
        raw = json.loads(text)
    except ValueError:
        raw = text.strip() if variant == "free" else None
    if variant == "names":
        return raw if raw in actions else None
    if isinstance(raw, str) and len(raw) == 1 and raw in key:
        return actions[key.index(raw)]
    return None


def run(name, plan):
    path = here / (name + ".jsonl")
    jobs = shuffled(plan)
    existing = records(path) if path.exists() else []
    version = api("version")["version"]
    model = jobs[0][-1]["model"]
    digest = next(r["digest"] for r in api("tags")["models"] if r["name"] == model)
    assert len(existing) <= len(jobs)
    with path.open("a") as f:
        for n, (uid, variant, expected, key, body) in enumerate(jobs):
            info = dict(
                id=uid,
                variant=variant,
                expected=expected,
                model=model,
                digest=digest,
                engine=version,
                hash=signature(body),
            )
            if n < len(existing):
                assert all(existing[n][k] == v for k, v in info.items())
                continue
            res = api("chat", body)
            content = res["message"]["content"]
            info.update(
                content=content,
                pred=decode(content, key, variant),
                tokens=res.get("prompt_eval_count"),
                done=res["done_reason"],
                ms=round(res["total_duration"] / 1e6),
            )
            f.write(json.dumps(info, ensure_ascii=False) + "\n")
            f.flush()
            if n % 100 == 0 or n + 1 == len(jobs):
                print(name, n + 1, len(jobs), flush=True)


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


if __name__ == "__main__" and argv[1:] == ["diagnostic"]:
    run("diagnostic", diagnostic())

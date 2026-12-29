import hashlib, itertools, json, time, sys, urllib.request
from pathlib import Path

here = Path(__file__).resolve().parent
main = "qwen2.5:7b"
coder = "qwen2.5-coder:7b"
digests = {main: "845dbda0ea48", coder: "dae161e27b0e"}
tags = "ABCD"
actions = ["answer", "ask_details", "propose_action", "escalate"]
hello = "Добрый день. "
prompt = (here.parent / "pilot" / "prompt.txt").read_text().strip()
base = json.loads((here.parent / "pilot" / "pairs.json").read_text())
first, tail = prompt.split(" A = ", 1)
choices, end = ("A = " + tail).split(". Правила важнее ")
options = choices.split(", ")
assert len(options) == 4


def instruction(key, order, names=False):
    opts = [key[i] + options[i][1:] for i in range(4)]
    if names:
        opts = [s[4:] for s in opts]
    text = (
        first
        + " "
        + ", ".join(opts[tags.index(x)] for x in order)
        + ". Правила важнее "
        + end
    )
    if names:
        text = text.replace(
            "Выведи одну латинскую букву.",
            "Выведи одно название действия на английском из списка.",
        )
    return text


assert instruction(tags, tags) == prompt


def query(row, prefix):
    return (
        "Правила компании\n"
        + "\n".join(row["rules"])
        + "\nФакты\n"
        + json.dumps(row["facts"], ensure_ascii=False)
        + "\nОбращение\n"
        + prefix
        + row["text"]
    )


def api(path, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/" + path,
        body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=150) as f:
        return json.load(f)


def series(file, model, plan):
    engine = api("version")["version"]
    digest = next(m["digest"] for m in api("tags")["models"] if m["name"] == model)
    assert digest.startswith(digests[model])
    path = here / (file + ".jsonl")
    memo = (
        {r["id"]: r for r in map(json.loads, path.read_text().splitlines())}
        if path.exists()
        else {}
    )
    start = time.time()
    with path.open("a") as f:
        for i, (uid, row, prefix, key, order) in enumerate(plan, 1):
            names = key == "names"
            system = instruction(tags if names else key, order, names)
            body = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": query(row, prefix)},
                ],
                "format": {"type": "string", "enum": actions if names else list(tags)},
                "stream": False,
                "options": {
                    "temperature": 0,
                    "seed": 42,
                    "num_predict": 8,
                    "num_ctx": 2048,
                },
            }
            sig = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            if uid in memo:
                assert memo[uid]["hash"] == sig
                continue
            res = api("chat", body)
            raw = json.loads(res["message"]["content"])
            assert raw in body["format"]["enum"]
            pred = raw if names else actions[key.index(raw)]
            rec = dict(
                id=uid,
                model=model,
                engine=engine,
                content=res["message"]["content"],
                tokens=res.get("prompt_eval_count"),
                digest=digest,
                hash=sig,
                raw=raw,
                pred=pred,
                ms=round(res["total_duration"] / 1e6),
                done=res.get("done_reason"),
            )
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 100 == 0 or i == 1:
                print(file, i, round(time.time() - start, 1), flush=True)
    print("done", file, i, flush=True)


def grid():
    for perm in itertools.permutations(tags):
        key = "".join(perm)
        if key in ("ABCD", "BCDA", "CDAB", "DABC"):
            continue
        for r in base:
            for h, p in enumerate(("", hello)):
                yield f'{key}:{r["id"]}:{h}', r, p, key, tags


def orders():
    for order in ("BCDA", "CDAB", "DABC"):
        for r in base:
            for h, p in enumerate(("", hello)):
                yield f'{order}:{r["id"]}:{h}', r, p, tags, order


if __name__ == "__main__":
    series("permutations", main, grid())
    series("order", main, orders())

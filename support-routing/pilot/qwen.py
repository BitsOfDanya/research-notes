from pathlib import Path
import hashlib, json, urllib.request, time

root = Path(__file__).resolve().parent
rows = json.loads((root / "pairs.json").read_text())
prompt = (root / "prompt.txt").read_text().strip()
import sys

variant = sys.argv[1] if len(sys.argv) > 1 else "main"
assert variant in ("main", "repeat", "rotate", "fresh", "names", "rotate2", "rotate3")
mapping = {"rotate": "BCDA", "rotate2": "CDAB", "rotate3": "DABC"}.get(variant, "ABCD")
prompt = prompt.translate(str.maketrans("ABCD", mapping))
actions = ["answer", "ask_details", "propose_action", "escalate"]
if variant == "names":
    for letter in "ABCD":
        prompt = prompt.replace(letter + " = ", "")
    prompt = prompt.replace(
        "Выведи одну латинскую букву.",
        "Выведи одно название действия на английском из списка.",
    )
if variant == "fresh":
    rows = json.loads((root / "fresh.json").read_text())
if variant == "repeat":
    rows = rows[::-1]
path = root / ("qwen.jsonl" if variant == "main" else "qwen_" + variant + ".jsonl")


def runtime():
    def read(endpoint):
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/" + endpoint, timeout=20
        ) as response:
            return json.load(response)

    digest = next(
        m["digest"] for m in read("tags")["models"] if m["name"] == "qwen2.5:7b"
    )
    return read("version")["version"], digest


engine = digest = None
memo = {}
if path.exists():
    for l in path.read_text().splitlines():
        rec = json.loads(l)
        memo[rec["input"]] = rec
for mode in ("full", "text", "rules", "facts") if variant == "main" else ("full",):
    for r in rows:
        ctx = ""
        if mode in ("full", "rules"):
            ctx += "Правила компании\n" + "\n".join(r["rules"]) + "\n"
        if mode in ("full", "facts"):
            ctx += "Факты\n" + json.dumps(r["facts"], ensure_ascii=False) + "\n"
        for greeting in (True, False) if variant == "repeat" else (False, True):
            query = (
                ctx + "Обращение\n" + ("Добрый день. " if greeting else "") + r["text"]
            )
            if query in memo:
                continue
            body = {
                "model": "qwen2.5:7b",
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": query},
                ],
                "format": {
                    "type": "string",
                    "enum": actions if variant == "names" else list("ABCD"),
                },
                "stream": False,
                "options": {
                    "temperature": 0,
                    "seed": 42,
                    "num_predict": 8,
                    "num_ctx": 2048,
                },
            }
            if engine is None:
                engine, digest = runtime()
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/chat",
                json.dumps(body).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                res = json.load(resp)
            out = json.loads(res["message"]["content"])
            if variant == "names":
                out = "ABCD"[actions.index(out)]
            assert out in ("A", "B", "C", "D")
            out = out.translate(str.maketrans(mapping, "ABCD"))
            rec = dict(
                mode=mode,
                engine=engine,
                digest=digest,
                hash=hashlib.sha256(
                    json.dumps(body, sort_keys=True).encode()
                ).hexdigest(),
                content=res["message"]["content"],
                done=res.get("done_reason"),
                first_id=r["id"],
                greet=greeting,
                input=query,
                model=res["model"],
                ms=round(res["total_duration"] / 1e6),
                tokens=res.get("prompt_eval_count"),
                pred={
                    "A": "answer",
                    "B": "ask_details",
                    "C": "propose_action",
                    "D": "escalate",
                }[out],
            )
            with path.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            memo[query] = rec
            if len(memo) % 30 == 1:
                print(mode, len(memo), rec["ms"], flush=True)

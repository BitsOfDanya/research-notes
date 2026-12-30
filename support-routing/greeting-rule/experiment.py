import hashlib
import json
import random
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent
model = "qwen2.5:7b"
prompt = (root.parent / "pilot" / "prompt.txt").read_text().strip()
intro = "Добрый день. "
actions = ["answer", "ask_details", "propose_action", "escalate"]
rule = "Приветствие не влияет на выбор действия."


def system(extra):
    anchor = "Выведи одну латинскую букву."
    assert prompt.endswith(anchor)
    return prompt.replace(anchor, extra + " " + anchor) if extra else prompt


def api(endpoint, body=None):
    url = "http://127.0.0.1:11434/api/" + endpoint
    request = urllib.request.Request(
        url,
        None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=180) as result:
        return json.load(result)


def payload(r, text, extra):
    user = (
        "Правила компании\n"
        + "\n".join(r["rules"])
        + "\nФакты\n"
        + json.dumps(r["facts"], ensure_ascii=False)
        + "\nОбращение\n"
        + text
    )
    return dict(
        model=model,
        messages=[
            dict(role="system", content=system(extra)),
            dict(role="user", content=user),
        ],
        format=dict(type="string", enum=list("ABCD")),
        stream=False,
        options=dict(temperature=0, seed=42, num_predict=8, num_ctx=2048),
    )


def jobs(split, specs):
    pairs = json.loads(
        (
            root.parent
            / "pilot"
            / ("pairs.json" if split == "test" else "val_pairs.json")
        ).read_text()
    )
    data = []
    for row in pairs:
        for mode, (extra, strip) in specs.items():
            for hello in [False, True]:
                message = (intro if hello else "") + row["text"]
                if strip:
                    message = message.removeprefix(intro)
                data.append(
                    (
                        dict(
                            split=split,
                            id=row["id"],
                            mode=mode,
                            hello=hello,
                            gold="ABCD"[actions.index(row["action"])],
                        ),
                        payload(row, message, extra),
                    )
                )
    random.Random(2718).shuffle(data)
    return data


def run(name, plan):
    version = api("version")["version"]
    digest = next(m["digest"] for m in api("tags")["models"] if m["name"] == model)
    print(version, digest, len(plan), flush=True)
    assert (
        digest == "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
        and version == "0.40.19"
    )
    path = root / (name + ".jsonl")
    existing = (
        list(map(json.loads, path.read_text().splitlines())) if path.exists() else []
    )
    assert len(existing) <= len(plan)
    with path.open("a") as f:
        for j, (meta, body) in enumerate(plan):
            key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            info = dict(**meta, model=model, version=version, digest=digest, hash=key)
            if j < len(existing):
                assert all(existing[j][k] == v for k, v in info.items())
                continue
            result = api("chat", body)
            raw = result["message"]["content"]
            letter = json.loads(raw)
            assert letter in list("ABCD") and result["done_reason"] == "stop"
            info.update(
                raw=raw,
                pred=letter,
                tokens=result["prompt_eval_count"],
                done=result["done_reason"],
                ms=round(result["total_duration"] / 1e6),
            )
            f.write(json.dumps(info, ensure_ascii=False) + "\n")
            f.flush()
            if j % 36 == 0 or j + 1 == len(plan):
                print(name, j + 1, flush=True)


specs = {"original": ("", False), "rule": (rule, False), "strip": ("", True)}
if __name__ == "__main__":
    plan = jobs("test", specs)
    run(
        "main",
        [(dict(m, rep=i), b) for i, p in enumerate([plan, plan[::-1]]) for m, b in p],
    )

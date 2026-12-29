from cases import cases, dataset, root, prefix
from collections import Counter, defaultdict
import json, os, time, sys

os.environ.update(USE_TF="0", TOKENIZERS_PARALLELISM="false", HF_HUB_OFFLINE="1")
import torch, numpy as np
from transformers import AutoTokenizer, AutoModel, AutoConfig
from sklearn.feature_extraction.text import TfidfVectorizer
from safetensors.torch import load_file
from huggingface_hub import snapshot_download

torch.set_num_threads(3)
train = dataset("train")
bank = list(dict.fromkeys(r["message"] for r in train))
assert len(bank) == 233


def label(t, key):
    c = Counter(r[key] for r in train if r["message"] == t)
    prior = Counter(r[key] for r in train)
    return min(c, key=lambda a: (-c[a], -prior[a], a))


tags = [(label(t, "action"), label(t, "category")) for t in bank]
starts = [
    "",
    prefix,
    "Здравствуйте! ",
    "Привет! ",
    "Спасибо. ",
    "Уже надоело разбираться, очень раздражает! ",
    "Мне нравится ваш сервис, спасибо за помощь! ",
]
models = {
    "MiniLM": (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "86741b4e3f5cb7765a600d3a3d55a0f6a6cb443d",
    ),
    "BGE-M3": ("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"),
}


@torch.inference_mode()
def embed(name, texts):
    if name == "TF-IDF":
        vect = TfidfVectorizer(ngram_range=(1, 2)).fit(bank)
        return vect.transform(texts).toarray()
    mid, rev = models[name]
    loc = snapshot_download(mid, revision=rev, local_files_only=True)
    tok = AutoTokenizer.from_pretrained(loc, local_files_only=True)
    if name == "BGE-M3":
        weights = snapshot_download(
            mid,
            revision="142964af7e05de16511657561de8e8750fc153a0",
            local_files_only=True,
        )
        from transformers.modeling_utils import no_init_weights

        with no_init_weights():
            model = AutoModel.from_config(AutoConfig.from_pretrained(loc))
        model.load_state_dict(load_file(weights + "/model.safetensors"), strict=True)
        assert all(
            torch.isfinite(p).all() for p in model.parameters()
        ), "weights contain non-finite numbers"
        print("Loaded BGE-M3", flush=True)
        model = model.float()
    else:
        model = AutoModel.from_pretrained(
            loc, use_safetensors=True, local_files_only=True
        )
    model.eval()
    chunks = []
    for i in range(0, len(texts), 16):
        x = tok(texts[i : i + 16], padding=True, truncation=False, return_tensors="pt")
        assert x["input_ids"].shape[1] <= 128
        out = model(**x).last_hidden_state
        mask = x["attention_mask"].unsqueeze(-1)
        vec = out[:, 0] if name == "BGE-M3" else (out * mask).sum(1) / mask.sum(1)
        assert torch.isfinite(vec).all() and torch.all(vec.norm(dim=1) > 0), (name, i)
        if i % 128 == 0:
            print(name, i, len(texts), flush=True)
        chunks.append(torch.nn.functional.normalize(vec, dim=1))
    return torch.cat(chunks).numpy()


for name in ("TF-IDF", "MiniLM", "BGE-M3"):
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    ts = time.monotonic()
    test = {"test": cases("test"), "validation": cases("validation")}
    texts = list(
        dict.fromkeys(
            bank
            + [p + r["text"] for group in test.values() for r in group for p in starts]
        )
    )
    vectors = embed(name, texts)
    scores = vectors @ vectors[: len(bank)].T
    assert np.isfinite(scores).all() and np.std(scores) > 0.001
    result = {}
    for split, group in test.items():
        records = []
        for r in group:
            variants = []
            for p in starts:
                s = scores[texts.index(p + r["text"])]
                j = int(np.argmax(s))
                variants.append(
                    dict(
                        prefix=p,
                        text=bank[j],
                        action=tags[j][0],
                        category=tags[j][1],
                        sim=float(s[j]),
                        gap=float(s[j] - np.partition(s, -2)[-2]),
                    )
                )
            records.append(dict(id=r["id"], variants=variants))
        result[split] = records
        for key in ("action", "category"):
            pair = [
                (v["variants"][0][key], v["variants"][1][key], r[key])
                for v, r in zip(records, group)
            ]
            print(
                name,
                split,
                key,
                len(pair),
                sum(a != b for a, b, y in pair),
                sum(a == y for a, b, y in pair),
                sum(b == y for a, b, y in pair),
                flush=True,
            )
    (root / (name + ".json")).write_text(
        json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False)
    )
    print("seconds", time.monotonic() - ts, flush=True)

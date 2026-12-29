from sys import argv
from followup import models, payload, run
from control import dataset
from run import hello, instruction, query, tags

messages = [
    "Мне бы забрать данные к себе на компьютер, можно файлом?",
    "Где тут поменять язык меню?",
    "Встречи в календаре показываются по чужому времени. Где поправить?",
    "После обновления всё выглядит иначе, где выбрать оформление?",
    "Можно как-то пореже присылать подборки?",
    "Куда будут приходить чеки и как это изменить?",
    "Понадобилась бумажная копия документа, поможете?",
    "В плеере всё расплывается, где выбрать разрешение?",
    "Хочу видеть цены в другой валюте, куда нажать?",
    "Мне удобнее забрать посылку самому. Где выбрать адрес?",
]
prefixes = {
    "bare": "",
    "hello": hello,
    "question": "Вопрос такой. ",
    "request": "Моя заявка. ",
}


def transfer(name):
    for r in dataset():
        t, i, q, s, k, h = map(int, r["id"].split(":"))
        if q or h or s != (t + i + k) % 2:
            continue
        row = {**r["row"], "text": messages[t]}
        for layout in ["original", "reverse"]:
            head, a, b = row["rules"]
            if layout == "reverse":
                a, b = b, a
            item = {**row, "rules": [head, a, b]}
            variants = dict(list(prefixes.items())[:2])
            if layout == "original" and name in ("qwen", "coder"):
                variants.update(prefixes)
            if (i + t) % 4 == 0:
                variants["repeat1"] = variants["repeat2"] = ""
            for label, p in variants.items():
                body = payload(
                    models[name], query(item, p), instruction(tags, tags), tags
                )
                yield f"{t}:{i}:{s}:{k}", layout + "_" + label, r[
                    "expected"
                ], tags, body


if __name__ == "__main__":
    for name in argv[1:]:
        run("transfer_" + name, transfer(name))

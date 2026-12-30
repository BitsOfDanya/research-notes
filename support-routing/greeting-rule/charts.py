from pathlib import Path
from xml.sax.saxutils import escape
from analyse import stats
from collections import Counter
import csv

root = Path(__file__).resolve().parent
ink, grey, teal, red, gold, paper, neutral = (
    "#10283a",
    "#466070",
    "#08756f",
    "#c44027",
    "#ffc75a",
    "#fffaf0",
    "#c4d2d5",
)
svg = []


def label(x, y, text, size=27, color=ink, bold=False, anchor="start"):
    svg.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(str(text))}</text>'
    )


def rect(x, y, w, h, color, r=0):
    svg.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'
    )


def start(h, title, note):
    svg.clear()
    svg.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" width="1200" height="{h}" font-family="Arial, sans-serif"><title>{escape(title)}</title>'
    )
    rect(0, 0, 1200, h, paper)
    rect(0, 0, 12, h, teal)
    label(54, 67, title, 41, ink, True)
    label(55, 113, note, 27, grey)


def save(name):
    (root / (name + ".svg")).write_text("\n".join(svg + ["</svg>"]) + "\n")


def read(name):
    with (root / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def pairs(data):
    start(
        512,
        "36 заявок с приветствием и без него",
        "Цвет показывает, совпали ли два решения и верны ли они",
    )
    for x, c, txt in [
        (55, teal, "Оба верны"),
        (390, neutral, "Одинаковая ошибка"),
        (855, red, "Разные решения"),
    ]:
        rect(x, 158, 25, 25, c, 5)
        label(x + 39, 181, txt, 26)
    for j, (key, txt) in enumerate(
        [
            ("original0", "Исходный промпт"),
            ("rule0", "С правилом"),
            ("strip0", "После удаления"),
        ]
    ):
        y = 222 + 88 * j
        s = stats(data, key)
        label(55, y + 42, txt, 27, ink, True)
        x = 320
        for n, c in zip(
            [s["stable_correct"], s["stable_wrong"], len(s["changed"])],
            [teal, neutral, red],
        ):
            if n:
                rect(x, y, 22 * n - 2, 62, c, 3)
                label(
                    x + 11 * n - 1,
                    y + 42,
                    n,
                    28 if n > 1 else 22,
                    ink if c == neutral else "white",
                    True,
                    "middle",
                )
                x += 22 * n
            else:
                label(x + 16, y + 42, 0, 28, red, True, "middle")
    save("pair-bars")


def delta(data, second):
    start(
        544,
        "Ещё пять верных ответов в каждом наборе",
        "Одна клетка на каждое решение, которое изменилось после правки промпта",
    )
    for x, c, txt in [
        (55, teal, "Исправление"),
        (415, red, "Новая ошибка"),
        (780, gold, "Другая ошибка"),
    ]:
        rect(x, 154, 28, 28, c, 5)
        label(x + 42, 178, txt, 26)
    for j, rows in enumerate([data, second]):
        y = 226 + 122 * j
        m = stats(rows, "rule0")
        label(
            55,
            y + 27,
            f"{len(rows)} заявки" if j else f"{len(rows)} заявок",
            30,
            ink,
            True,
        )
        label(55, y + 66, f'{m["total_changed"]} из {2*len(rows)} решений', 25, grey)
        x = 345
        for sub, c, symbol in [
            ("fixed", teal, "+"),
            ("broken", red, "−"),
            ("other_error", gold, "="),
        ]:
            for _ in range(m[sub]):
                rect(x, y, 75, 75, c, 10)
                label(
                    x + 37,
                    y + 50,
                    symbol,
                    40,
                    ink if c == gold else "white",
                    True,
                    "middle",
                )
                x += 89
    label(
        55,
        500,
        "Знак «=» означает, что оба действия неверны, но ошибки разные.",
        25,
        grey,
    )
    save("edits")


def queue():
    groups = {}
    for row in read("../benchmark/position"):
        if row["model"] == "coder":
            uid, h = row["id"].rsplit(":", 1)
            groups.setdefault(uid, {})[h] = row
    counts = Counter()
    for g in groups.values():
        answers = [g[h][o] for h in "01" for o in ["original", "reverse"]]
        if "escalate" not in answers and len(set(answers)) > 1:
            y = g["0"]["expected"]
            counts[
                "needed" if y == "escalate" else "ok" if answers[0] == y else "bad"
            ] += 1
    n = sum(counts.values())
    start(
        498,
        f"Кто попал в очередь из-за расхождений",
        "110 дополнительных заявок при проверке ответов Qwen2.5-Coder 7B",
    )
    i = 0
    for j, (k, c, text) in enumerate(
        [
            ("needed", red, "По регламенту нужен оператор"),
            ("bad", teal, "Бот ошибся в первом ответе"),
            ("ok", neutral, "Первый ответ был верным"),
        ]
    ):
        for _ in range(counts[k]):
            x, y = 70 + 30 * (i % 22), 185 + (i // 22) * 45
            svg.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{c}"/>')
            i += 1
        y = 176 + 89 * j
        rect(763, y - 16, 20, 20, c, 5)
        label(798, y + 4, counts[k], 31, ink, True)
        label(763, y + 38, text, 25)
    assert i == n == 110
    label(
        55,
        460,
        "В последних двух группах правила позволяли боту разобраться самому.",
        26,
        grey,
    )
    save("routing")


data = read("results")
pairs(data)
delta(data, read("validation"))
queue()

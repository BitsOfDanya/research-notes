from html import escape
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
topics = {
    "format": ("File format", "Формат файла"),
    "language": ("Language", "Язык сайта"),
    "timezone": ("Time zone", "Часовой пояс"),
    "theme": ("Theme", "Оформление"),
    "frequency": ("Digest", "Рассылка"),
    "channel": ("Receipts", "Квитанции"),
    "size": ("Paper size", "Формат бумаги"),
    "quality": ("Video quality", "Качество видео"),
    "currency": ("Currency", "Валюта"),
    "pickup": ("Pickup", "Самовывоз"),
}


def chart(data, ru=False):
    navy = "#122c51"
    blue = "#174ea6"
    orange = "#c43913"
    grey = "#4a6076"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 808" width="1920" height="1616">',
        '<rect width="960" height="808" fill="#fffaf0"/>',
    ]

    def label(x, y, s, size=22, color=navy, bold=False, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{align}" font-size="{size}" font-weight="{700 if bold else 400}" font-family="Arial, sans-serif">{escape(str(s))}</text>'
        )

    def box(x, y, w, h, color):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" rx="2"/>'
        )

    def local(a, b):
        return b if ru else a

    label(
        24,
        46,
        local(
            "Moving the matching clause to the top",
            "Если поставить нужное условие первым",
        ),
        32,
        navy,
        True,
    )
    label(
        24,
        84,
        local(
            "Change in correct decisions per 96 paired requests",
            "Изменение числа верных ответов на 96 парах в каждой теме",
        ),
        23,
        grey,
    )
    models = {"general": "Qwen2.5 7B", "coder": "Coder 7B", "granite": "Granite 2B"}

    def diff(m, t):
        stats = data[m]["topics"][t]
        assert stats["n"] == 96
        return stats["first"] - stats["second"]

    bound = max(abs(diff(m, t)) for m in models for t in topics)
    scale = 76 / max(1, bound)
    for j, t in enumerate(topics):
        y = 179 + 50 * j
        if j % 2 == 0:
            box(16, y - 22, 928, 45, "#f1ede5")
        label(25, y + 8, topics[t][int(ru)], 22)
    for i, (m, name) in enumerate(models.items()):
        x = 301 + 239 * i
        label(x + 26, 136, name, 24, navy, True, "middle")
        box(x - 1, 152, 2, 501, "#b7bdc0")
        for j, t in enumerate(topics):
            y = 179 + 50 * j
            n = diff(m, t)
            color = blue if n > 0 else orange if n < 0 else grey
            if n:
                box(x + min(n * scale, 0), y - 10, abs(n) * scale, 20, color)
            label(x + 135, y + 8, f"{n:+d}" if n else "0", 22, color, True, "end")
    box(18, 668, 923, 2, "#bcc4c6")
    label(25, 711, local("All 960 pairs", "Все 960 пар"), 23, navy, True)
    for i, m in enumerate(models):
        n = sum(diff(m, t) for t in topics)
        assert n == data[m]["first"] - data[m]["second"]
        label(327 + 239 * i, 711, f"{n:+d}", 26, navy, True, "middle")
    for x, c, s in [
        (
            26,
            blue,
            local("More correct with clause first", "Больше верных, если первым"),
        ),
        (
            471,
            orange,
            local("More correct with clause second", "Больше верных, если вторым"),
        ),
    ]:
        box(x, 759, 17, 17, c)
        label(x + 28, 775, s, 21)
    return "\n".join(svg + ["</svg>"]) + "\n"


if __name__ == "__main__":
    data = json.loads((root / "position.json").read_text())
    if "--ru" in sys.argv:
        print(chart(data, True), end="")
    else:
        (root / "position.svg").write_text(chart(data))

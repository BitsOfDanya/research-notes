from pathlib import Path
from paired import compare


def plot():
    models = [
        ("Qwen2.5 7B", compare("control", "general")),
        ("Qwen2.5-Coder 7B", compare("control", "coder")),
    ]
    states = [
        ("broken", "Correct to wrong", "#ff987b"),
        ("fixed", "Wrong to correct", "#60ddbd"),
        ("both_wrong", "Wrong both ways", "#afbbd9"),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 354" width="920" height="354" role="img" aria-label="Decision changes after adding a greeting">',
        '<rect width="920" height="354" rx="16" fill="#101b2d"/>',
    ]

    def text(x, y, value, size, color="#f7f9fc", weight=400, anchor="start"):
        parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" font-family="Helvetica Neue,Arial,sans-serif">{value}</text>'
        )

    text(32, 48, "What changed after “Добрый день.”", 30, weight=650)
    text(
        32,
        83,
        "480 paired requests per model  /  Only changed decisions are shown",
        19,
        "#b4c2da",
    )
    for i, (name, counts) in enumerate(models):
        y = 115 + 77 * i
        text(32, y + 31, name, 21, weight=600)
        x = 244
        for key, _, color in states:
            width = counts[key] * 14
            parts.append(
                f'<rect x="{x}" y="{y}" width="{width-2}" height="47" rx="4" fill="{color}"/>'
            )
            text(x + width / 2 - 1, y + 31, counts[key], 22, "#101b2d", 700, "middle")
            x += width
        text(880, y + 31, sum(counts.values()), 25, weight=650, anchor="end")
    parts.append('<path d="M32 268 H888" stroke="#384960"/>')
    for x, (_, name, color) in zip((34, 312, 603), states):
        parts.append(f'<circle cx="{x+6}" cy="308" r="7" fill="{color}"/>')
        text(x + 24, 315, name, 20)
    parts.append("</svg>")
    Path(__file__).with_name("greetings.svg").write_text("\n".join(parts) + "\n")


if __name__ == "__main__":
    plot()

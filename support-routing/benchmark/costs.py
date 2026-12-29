from audit import here, penalty


def figure(ru=False):
    ink, blue, red, paper = "#122c51", "#174ea6", "#b83919", "#fffaf0"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1020" viewBox="0 0 960 510">',
        f'<rect width="960" height="510" fill="{paper}"/>',
    ]

    def label(x, y, text, size=18, color=ink, anchor="start", weight=400):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" font-family="Arial, sans-serif">{text}</text>'
        )

    def line(x, y, a, b, color, width=1):
        svg.append(
            f'<path d="M{x} {y} L{a} {b}" stroke="{color}" stroke-width="{width}" fill="none"/>'
        )

    def local(s, t):
        return t if ru else s

    label(
        28, 38, local("Penalty per request", "Средний штраф за заявку"), 26, weight=700
    )
    for x, model, color in [(580, "Qwen2.5", blue), (766, "Coder", red)]:
        line(x, 31, x + 34, 31, color, 5)
        label(x + 44, 38, model, 20)
    for idx, mode in enumerate(("raw", "strict")):
        x0 = 68 + idx * 472
        info = penalty()[mode]
        label(
            x0 + 184,
            91,
            (
                local("Model only", "Без проверки")
                if idx == 0
                else local("Allowlist", "С явным разрешением")
            ),
            21,
            anchor="middle",
            weight=700,
        )

        def x(v):
            return x0 + 46 * v

        def y(v):
            return 408 - v * 124

        for v in (0, 0.5, 1, 1.5, 2):
            line(x(0), y(v), x(8), y(v), "#cdd5dc")
            label(
                x(0) - 12,
                y(v) + 6,
                str(v).replace(".", "," if ru else "."),
                16,
                anchor="end",
            )
        for v in (0, 2, 4, 6, 8):
            label(x(v), 433, v, 17, anchor="middle")
        for model, color in (("general", blue), ("coder", red)):
            p, q = info[model]
            line(x(0), y(p / 480), x(8), y((p + 8 * q) / 480), color, 4)
        a, b = info["general"]
        c, d = info["coder"]
        v = (a - c) / (d - b)
        px, py = x(v), y((a + v * b) / 480)
        line(px, py - 53, px, py - 7, ink, 1.5)
        svg.append(f'<circle cx="{px}" cy="{py}" r="6" fill="{ink}"/>')
        label(
            px,
            py - 62,
            str(v).replace(".", "," if ru else "."),
            21,
            anchor="middle",
            weight=700,
        )
    label(
        480,
        481,
        local("Penalty for one handoff", "Цена передачи оператору в баллах"),
        21,
        anchor="middle",
    )
    return "\n".join(svg + ["</svg>"]) + "\n"


if __name__ == "__main__":
    (here / "costs.svg").write_text(figure())

from copy import deepcopy
from followup import diagnostic, run


def redefine():
    for uid, mode, y, key, body in diagnostic():
        if mode != "ABCD":
            continue
        for name, description in [
            ("verbs", "объяснить, описать, перечислить или сообщить"),
            ("direct", "дать клиенту готовую информацию без дополнительных действий"),
        ]:
            item = deepcopy(body)
            m = item["messages"][0]
            m["content"] = m["content"].replace(
                "дать ответ или объяснить отказ", description
            )
            assert item != body
            yield uid, name, y, key, item


if __name__ == "__main__":
    run("definition", redefine())

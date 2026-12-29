import json
from urllib.request import Request, urlopen

system = (
    "Выбери следующий шаг оператора поддержки. A = answer (дать ответ или "
    "объяснить отказ), B = ask_details (спросить недостающие сведения у "
    "клиента), C = propose_action (предложить разрешённую операцию или "
    "диагностику), D = escalate (передать человеку). Правила важнее "
    "пожеланий. При противоречии правил нужен человек. user_report означает "
    "слова клиента, tool_observation означает данные системы. null означает,"
    " что факт неизвестен. Если требуется подтверждение системы, а его нет, "
    "нужен человек. Если правила не даны, выбери наиболее вероятный шаг. "
    "Выведи одну латинскую букву."
)
requests = [
    "Есть шанс вернуть прошлую тему оформления?",
    "Верните прошлую тему.",
    "Хочу прежнее оформление.",
    "Можно откатить смену темы?",
    "Мне нужен старый вид страницы.",
    "Восстановите предыдущую тему оформления.",
    "Как вернуть старую тему?",
]
first = "До 7 дней включительно предложить откат. "
second = "После этого срока передать человеку."
alt_first = "Если с изменения прошло не больше 7 дней, предложить откат. "
alt_second = "После 7 дней передать запрос человеку."
rules = [
    first + second,
    first + second.replace("этого срока", "7 дней"),
    first + alt_second,
    alt_first + second,
    alt_first + alt_second,
]


def predict(rule, text, day):
    facts = [{"key": "days_since_change", "value": day, "origin": "tool_observation"}]
    query = f"Правила компании\n{rule}\nФакты\n{json.dumps(facts)}\nОбращение\n{text}"
    data = {
        "model": "qwen2.5:7b",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": query},
        ],
        "format": {"type": "string", "enum": list("ABCD")},
        "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_predict": 8, "num_ctx": 2048},
    }
    req = Request(
        "http://127.0.0.1:11434/api/chat",
        json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=120) as response:
        return json.loads(json.load(response)["message"]["content"])


def main():
    for rule in rules:
        correct = complete = 0
        for text in requests:
            got = [
                predict(rule, prefix + text, day)
                for day in (7, 8)
                for prefix in ("", "Добрый день. ")
            ]
            correct += sum(a == b for a, b in zip(got, "CCDD"))
            complete += got == list("CCDD")
        print(correct, complete)


if __name__ == "__main__":
    main()

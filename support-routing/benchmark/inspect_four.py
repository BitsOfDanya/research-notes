def inspect_four(expected, decisions):
    left, right = expected
    if left == right:
        raise ValueError("Ожидаются разные действия")
    decisions = tuple(decisions)
    a, b, c, d = decisions
    return {
        "greeting_flips": int(a != b) + int(c != d),
        "fact_flips": int(a != c) + int(b != d),
        "correct": sum(x == y for x, y in zip(decisions, (left, left, right, right))),
        "passed": a == b == left and c == d == right,
    }


if __name__ == "__main__":
    print(inspect_four("CA", "CAAD"))
    print(inspect_four("CA", "AAAA"))

from clause_order import check_inputs, swapped
from control import plan
from run import digests, series

model = "granite3.3:2b"
digests[model] = "07bd1f170855"


def interleaved():
    for a, b in zip(plan(), swapped(), strict=True):
        uid = a[0]
        t, i, q, s, k, h = map(int, uid.split(":"))
        pair = [("original", a), ("reverse", b)]
        if (i + q + s + h) % 2:
            pair.reverse()
        for label, task in pair:
            yield (f"{uid}:{label}", *task[1:])


if __name__ == "__main__":
    check_inputs()
    series("granite", model, interleaved())

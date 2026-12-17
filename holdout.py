"""Second-stage checks. Imported only after a run has finished."""

from itertools import combinations
from math import comb, gcd
from random import Random
from pathlib import Path
import json
from sandbox import check


def factors(n):
    ret = []
    for k in range(2, n + 1):
        while n % k == 0:
            ret.append(k)
            n //= k
    return ret


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        nxt = [i]
        for j, y in enumerate(b, 1):
            nxt.append(min(nxt[-1] + 1, row[j] + 1, row[j - 1] + (x != y)))
        row = nxt
    return row[-1]


def examples(name):
    rng = Random(20261217)

    def num():
        return rng.randrange(1, 10000)

    def arr():
        return [rng.randint(-9, 9) for _ in range(rng.randint(1, 8))]

    def pair():
        return [num(), num()]

    def sorted_query():
        return [
            sorted(rng.sample(range(-12, 12), rng.randint(1, 10))),
            rng.randint(-12, 11),
        ]

    def lis(a):
        return max(
            k
            for k in range(len(a) + 1)
            if any(list(seq) == sorted(set(seq)) for seq in combinations(a, k))
        )

    def balanced(s):
        while "()" in s:
            s = s.replace("()", "")
        return not s

    def word():
        return "".join(rng.choices("abc", k=rng.randrange(5)))

    gen, oracle = {
        "gcd": (pair, gcd),
        "bitcount": (lambda: [num()], int.bit_count),
        "find_in_sorted": (sorted_query, lambda a, v: a.index(v) if v in a else -1),
        "quicksort": (lambda: [arr()], sorted),
        "max_sublist_sum": (
            lambda: [arr()],
            lambda a: max(
                sum(a[i:j]) for i in range(len(a) + 1) for j in range(i, len(a) + 1)
            ),
        ),
        "pascal": (
            lambda: [rng.randint(1, 36)],
            lambda n: [[comb(i, j) for j in range(i + 1)] for i in range(n)],
        ),
        "get_factors": (lambda: [rng.randint(1, 300)], factors),
        "lis": (lambda: [arr()], lis),
        "levenshtein": (lambda: [word(), word()], distance),
        "is_valid_parenthesization": (
            lambda: [
                "".join(rng.choices("()", k=rng.randrange(2, 17)))
                if num() % 2
                else "(" * rng.randint(1, 10)
                + "()" * rng.randint(1, 6)
                + ")" * rng.randint(1, 10)
            ],
            balanced,
        ),
    }[name]
    used = [
        json.loads(x)[0]
        for x in Path("fixtures", name + ".json").read_text().splitlines()
        if x.strip()
    ]
    cases = []
    for _ in range(2000):
        args = gen()
        if args in used:
            continue
        result = oracle(*args)
        if name == "pascal" and len(str(result)) > 3000:
            continue
        used.append(args)
        cases.append([args, result])
        if len(cases) == 20:
            break
    return cases


def validate(name, src):
    cases = examples(name)
    results = []
    for i in range(0, len(cases), 4):
        results.extend(check(src, name, cases[i : i + 4]))
    return sum(r["ok"] for r in results), len(cases)

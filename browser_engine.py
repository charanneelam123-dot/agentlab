"""Runs inside a disposable Pyodide worker. Only packaged Python examples are executable."""

import json
import sys
import re
import ast

if __name__ == "browser_engine":
    from lab import patch
    from mutate import edits
from math import exp
from collections import Counter


def features(a):
    old, new = a["old"], a["new"]

    def op(s):
        return Counter(re.findall("\\w+|==|!=|>=|<=|[^\\s]", s))

    before, after = op(old), op(new)
    v = {
        "bias": 1,
        "growth": min(3, max(-3, len(new) - len(old))) / 3,
        "return": int(old.startswith("return ")),
        "branch": int(old.startswith("if ")),
        "call": int("(" in old),
        "constant": int(new.endswith(("True", "False", "[]"))),
    }
    for prefix, delta in [("add", after - before), ("drop", before - after)]:
        for token in delta:
            v[
                prefix
                + ":"
                + (
                    "var"
                    if token.isidentifier() and token not in ("max", "min", "return")
                    else token
                )
            ] = 1
    return v


def train(rows):
    weights = Counter()
    for epoch in range(45):
        gradient = Counter()
        for a, y in rows:
            x = features(a)
            residual = (
                y - 1 / (1 + exp(-sum(weights[k] * t for k, t in x.items())))
            ) * (5 if y else 1)
            for k, t in x.items():
                gradient[k] += residual * t
        for k, v in gradient.items():
            weights[k] += 0.65 * (v / len(rows) - 0.02 * weights[k])
    return dict(weights)


def test(source, cases):
    ns = {}
    exec(compile(source, "<fixture>", "exec"), ns)
    passed = set()
    fail = ""

    def tick(frame, event, arg):
        nonlocal left
        if event == "line":
            left -= 1
            if left < 0:
                raise TimeoutError("line limit")
        return tick

    for i, (args, expected) in enumerate(cases):
        left = 12000
        try:
            sys.settrace(tick)
            got = ns[name](*args)
        except Exception as e:
            got = type(e).__name__
        finally:
            sys.settrace(None)
        if type(got) == type(expected) and got == expected:
            passed.add(i)
        elif not fail:
            fail = f"{name}{tuple(args)!r} expected {expected!r}, got {got!r}"[:160]
    return passed, fail


def start(data, mode):
    global name, state, baseline, menu, tests, extra
    name = data["name"]
    source = data["src"]
    tests, extra = data["tests"], data["extra"]
    fn = next(n for n in ast.parse(source).body if getattr(n, "name", None) == name)
    state = dict(src=source, fn=name, bounds=(fn.lineno, fn.end_lineno))
    baseline, fail = test(source, tests)
    menu = []
    for a in edits(state):
        if a in menu:
            continue
        try:
            patch(state, a)
        except (SyntaxError, ValueError):
            continue
        menu.append(a)
        if len(menu) == 28:
            break
    if mode == "learned":
        menu.sort(
            key=lambda a: sum(
                v * data["weights"].get(k, 0) for k, v in features(a).items()
            ),
            reverse=True,
        )
    return json.dumps(
        dict(passed=len(baseline), total=len(tests), fail=fail, options=menu)
    )


def attempt(i):
    a = menu[i]
    source = patch(state, a)
    passed, fail = test(source, tests)
    result = dict(
        edit=a,
        passed=len(passed),
        total=len(tests),
        broken=len(baseline - passed),
        fail=fail,
    )
    if not fail:
        verified, why = test(source, extra)
        result.update(verified=len(verified), extra=len(extra), why=why)
    return json.dumps(result)

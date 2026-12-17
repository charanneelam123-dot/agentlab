"""Bounded, source-only mutation search. No reference patch access."""

import ast
import re


def edits(s):
    lines = s["src"].splitlines()
    lo, hi = s["bounds"]
    for text in lines[lo:hi]:
        line = text.strip()

        def edit(new):
            return dict(old=line, new=new)

        if not line or line.startswith("#"):
            continue
        # Generic accumulator, singleton base case and redundant arithmetic mutations.
        if line == "return []":
            for arg in re.findall(
                r"\b\w+\b", lines[lo - 1].partition("(")[2].partition(")")[0]
            ):
                yield edit(f"return [{arg}]")
        assignment = re.fullmatch(r"(\w+) = (.+)", line)
        if (
            assignment
            and text.startswith("        ")
            and re.search(r"(?m)^    " + assignment[1] + r" = ", s["src"])
        ):
            for agg in ("max", "min"):
                yield edit(f"{assignment[1]} = {agg}({assignment[1]}, {assignment[2]})")
        if line.startswith("return "):
            yield edit(re.sub(r"^return \d+ [+-] ", "return ", line))
        for match in re.finditer(r" (==|!=|>=|<=|<|>|\^=|\+=|-=|[-+*/]) ", line):
            for op in {
                "==": ["!=", "<=", ">="],
                "!=": ["=="],
                ">": [">=", "<"],
                "<": ["<=", ">"],
                "<=": ["<"],
                ">=": [">"],
                "^=": ["&=", "|="],
                "+=": ["-="],
                "-=": ["+="],
                "+": ["-"],
                "-": ["+"],
                "*": ["//"],
                "/": ["*"],
            }[match[1]]:
                yield edit(line[: match.start(1)] + op + line[match.end(1) :])
        if line.startswith("return ") and line[7:] in ["True", "False"]:
            for var in sorted(
                set(re.findall(r"^\s*(\w+)\s*=\s*0\s*$", s["src"], re.M))
            ):
                yield edit("return " + var + " == 0")
        if " = " in line:
            lhs, expr = line.split(" = ", 1)
            if expr.startswith(lhs + " + "):
                for op in ["max", "min"]:
                    yield edit(f"{lhs} = {op}(0, {expr})")
        try:
            tree = ast.parse(line.rstrip(":").replace("for ", "", 1))
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if (
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id
                in {s["fn"], "range"} | set(re.findall(r"def (\w+)", s["src"]))
            ):
                for arg in n.args:
                    old = ast.unparse(arg)
                    for delta in [" + 1", " - 1"]:
                        yield edit(
                            line.replace(
                                "(" + old + ",", "(" + old + delta + ","
                            ).replace(", " + old + ")", ", " + old + delta + ")")
                        )
                if len(n.args) == 2 and isinstance(n.args[0], ast.BinOp):
                    first = n.args[0]
                    for x in [first.left, first.right]:
                        yield edit(
                            "return "
                            + n.func.id
                            + "("
                            + ast.unparse(x)
                            + ", "
                            + ast.unparse(first)
                            + ")"
                        )

def patch(s, a):
    old, new = a["old"].strip(), a["new"].strip()
    if not old or not new or len(new) > 400 or len(new.splitlines()) != 1 or old == new:
        raise ValueError("Expected a different single line")
    lines = s["src"].splitlines(keepends=True)
    lo, hi = s["bounds"]
    hits = [i for i, x in enumerate(lines, 1) if lo < i <= hi and x.strip() == old]
    if len(hits) != 1:
        raise ValueError("Old line must match exactly once in function body")
    i = hits[0] - 1
    lines[i] = lines[i].replace(old, new, 1)
    src = "".join(lines)
    for node in ast.walk(ast.parse(src)):
        if getattr(node, "lineno", 0) == i + 1 and (
            isinstance(node, (ast.Import, ast.ImportFrom))
            or isinstance(node, ast.Name)
            and node.id
            in {
                "exec",
                "open",
                "eval",
                "print",
                "globals",
                "locals",
                "input",
                "breakpoint",
                "compile",
            }
            or str(getattr(node, "attr", getattr(node, "id", ""))).startswith("__")
        ):
            raise ValueError("Disallowed operation")
    return src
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

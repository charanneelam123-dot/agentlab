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

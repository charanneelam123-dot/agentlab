"""BugsInPy function-level trials. Run from repository root with CPython 3.12."""

import ast
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from lab import patch
from sandbox import check
from model import ask

settings = {
    "thefuck-31": (
        "Place the staged option immediately after git diff, before optional arguments.",
        "from types import SimpleNamespace as Cmd",
        "get_new_command(Cmd(script=x),None)",
        [
            ["git diff README", "git diff --staged README"],
            ["git diff", "git diff --staged"],
        ],
        [
            ["git diff -- src/a", "git diff --staged -- src/a"],
            ["git diff --stat", "git diff --staged --stat"],
            ["git diff a b", "git diff --staged a b"],
        ],
    ),
    "thefuck-32": (
        "Match the ls command with optional paths. Ignore commands with flags or other program names.",
        "from types import SimpleNamespace as Cmd",
        "match(Cmd(script=x),None)",
        [["false", False], ["ls", True], ["ls -a", False]],
        [
            ["ls ./src", True],
            ["lsblk", False],
            ["echo ls", False],
            ["ls -l /tmp", False],
        ],
    ),
    "tqdm-1": (
        "Respect the requested starting index and leave the progress wrapper's description unset.",
        "def tqdm_auto(seq,desc=None,**kwargs):\n    return seq if desc is None else []",
        "list(tenumerate(x[0],start=x[1]))",
        [[[["a"], 2], [[2, "a"]]], [[[], 0], []]],
        [
            [[[5, 6], -1], [[-1, 5], [0, 6]]],
            [[["x"], 0], [[0, "x"]]],
            [[[3], 100], [[100, 3]]],
        ],
    ),
    "youtube-dl-28": (
        "Decode valid HTML entities. Preserve an invalid Unicode entity literally, including the ampersand and semicolon.",
        "import re,html.entities as compat_html_entities\ncompat_chr=chr",
        "_htmlentity_transform(x)",
        [["#1114112", "&#1114112;"], ["#65", "A"], ["amp", "&"]],
        [
            ["#x110000", "&#x110000;"],
            ["#x41", "A"],
            ["unknown", "&unknown;"],
            ["#128512", "😀"],
        ],
    ),
    "youtube-dl-29": (
        "Normalize a date to YYYYMMDD. Return Python None if parsing fails.",
        "import re,datetime,email.utils\ncompat_str=str",
        "unified_strdate(x)",
        [["not a date", None], ["12 May 2010", "20100512"]],
        [["", None], [None, None], ["1 June 2011", "20110601"], ["nonsense", None]],
    ),
}


def source(meta):
    url = "https://raw.githubusercontent.com/{repo}/{rev}/{path}".format(**meta)
    with urllib.request.urlopen(url, timeout=30) as r:
        code = r.read().decode()
    node = next(
        n for n in ast.parse(code).body if getattr(n, "name", None) == meta["fn"]
    )
    src = ast.get_source_segment(code, node)
    if hashlib.sha256(src.encode()).hexdigest() != meta["sha256"]:
        raise ValueError("Source mismatch")
    return src


def evaluate(key, src, held=False):
    _, pre, call, visible, extra = settings[key]
    inputs = extra if held else visible
    rows = check(
        pre + "\n" + src + "\ndef run_case(x):return " + call,
        "run_case",
        [[[x], y] for x, y in inputs],
        fuel=15_000_000_000 if key == "youtube-dl-29" else 2_000_000_000,
    )
    fails = [
        f"{x!r} expected {y!r}, observed {r['actual']!r}"
        for (x, y), r in zip(inputs, rows)
        if not r["ok"] or y.__class__ is not r["actual"].__class__
    ]
    return len(rows) - len(fails), fails


def trial(key, meta, record=None):
    reference = source(meta["reference"])
    if evaluate(key, reference)[1] or evaluate(key, reference, True)[1]:
        raise ValueError(f"Upstream control failed for {key}")
    src = source(meta)
    n, fail = evaluate(key, src)
    if not fail:
        raise ValueError("No failure reproduced")
    result = dict(baseline=n, status="miss", attempts=[])
    lines = src.splitlines()
    state = dict(src=src, bounds=(1, len(lines)))
    schema = {
        "type": "object",
        "properties": {
            "line": {"type": "integer", "minimum": 2, "maximum": len(lines)},
            "replacement": {"type": "string"},
        },
        "required": ["line", "replacement"],
    }
    prompt = (
        "Fix this Python function by replacing exactly one line. Respond in JSON with line (integer) and replacement (complete line without indentation). Preserve general behavior. "
        + settings[key][0]
        + "\n"
        + "\n".join(f"{i}: {line}" for i, line in enumerate(lines, 1))
        + "\nFailure: "
        + fail[0]
        + "\nVisible cases (input, expected): "
        + repr(settings[key][3])
    )
    for i in range(3):
        if record is None:
            a, m = ask(prompt, model="qwen2.5-coder:3b", limit=100, schema=schema)
        else:
            saved = record["attempts"][i]
            a, m = saved["edit"], saved["metrics"]
        row = dict(edit=a, metrics=m)
        result["attempts"].append(row)
        try:
            idx = a["line"]
            if not 2 <= idx <= len(lines):
                raise ValueError("Bad line")
            candidate = patch(state, dict(old=lines[idx - 1], new=a["replacement"]))
        except (ValueError, SyntaxError, KeyError, TypeError, AttributeError) as e:
            row["rejected"] = type(e).__name__
            prompt += f"\nRejected {a}. Choose another valid single line."
            continue
        try:
            count, errors = evaluate(key, candidate)
        except (RuntimeError, ValueError) as exc:
            row["rejected"] = type(exc).__name__
            prompt += f"\nEdit {a} failed in the sandbox."
            continue
        row["visible"] = count
        if errors:
            prompt += f"\nPrevious edit {a} failed: {errors[0]}"
            continue
        score, miss = evaluate(key, candidate, True)
        row["extra"] = score
        result["status"] = "overfit" if miss else "pass"
        break
    print(key, result["status"], flush=True)
    return result


if __name__ == "__main__":
    meta = json.loads(Path("sources.json").read_text(encoding="utf-8-sig"))
    out = Path("field-results.json")
    replay = "--generate" not in sys.argv
    old = json.loads(out.read_text()) if replay else {}
    results = {}
    for key, item in meta.items():
        results[key] = trial(key, item, old[key] if replay else None)
        if not replay:
            out.with_suffix(".partial").write_text(json.dumps(results, indent=2))
    if not replay:
        out.with_suffix(".partial").replace(out)
    if replay and results != old:
        raise ValueError("Replay differs")

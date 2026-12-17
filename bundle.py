"""Rebuild the public runtime from shared patch rules, fixtures and training traces."""

from pathlib import Path
import ast
import json
from holdout import examples
from browser_engine import train


def read(file):
    return Path(file).read_text(encoding="utf-8-sig")


lab = read("lab.py")
patch = next(n for n in ast.parse(lab).body if getattr(n, "name", None) == "patch")
Path("docs/engine.py").write_text(
    read("mutate.py")
    + "\n"
    + ast.get_source_segment(lab, patch)
    + "\n"
    + read("browser_engine.py"),
    encoding="utf8",
)
rows = {}
for tag in ["control", "ranked", "coder", "hybrid"]:
    for name, run in json.loads(read("docs/" + tag + ".json")).items():
        for t in run["trace"]:
            if t.get("total"):
                a = t["edit"]
                rows[name, a["old"], a["new"]] = (a, int(t["passed"] == t["total"]))
tasks = {}
for file in sorted(Path("fixtures").glob("*.py")):
    name = file.stem
    training = [v for k, v in rows.items() if k[0] != name]
    tasks[name] = dict(
        name=name,
        src=read(file),
        tests=[
            json.loads(x)
            for x in read(file.with_suffix(".json")).splitlines()
            if x.strip()
        ],
        extra=examples(name),
        weights=train(training),
        training=len(training),
    )
Path("docs/tasks.json").write_text(json.dumps(tasks, indent=1), encoding="utf8")

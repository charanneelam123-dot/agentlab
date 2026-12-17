import os
import sys
import lab
from pathlib import Path

os.environ["LAB_DB"] = sys.argv[1] + ".db"
if sys.argv[1] not in {"original", "numbered", "ranked", "coder"}:
    raise ValueError("Unknown experiment")
os.environ["LAB_STRATEGY"] = "ranked" if sys.argv[1] == "coder" else sys.argv[1]
os.environ["LAB_MODEL"] = "qwen2.5-coder:3b" if sys.argv[1] == "coder" else "llama3.2"

for p in sorted(Path("fixtures").glob("*.py")):
    with lab.db() as c:
        if c.execute(
            "select 1 from events where stage='Start' and json_extract(data,'$.file')=?",
            (p.name,),
        ).fetchone():
            continue
    lab.demo(p.stem, 3, False)

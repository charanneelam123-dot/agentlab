"""Replay recorded ranked proposals, then run deterministic fallback from scratch."""

import os
import json
from pathlib import Path
import lab
import sqlite3
import time


os.environ["LAB_DB"] = "hybrid.db"
os.environ["LAB_STRATEGY"] = "ranked"

con = sqlite3.connect("ranked.db")
for path in sorted(Path("fixtures").glob("*.py")):
    name = path.stem
    for _ in range(300):
        row = con.execute(
            "select id from events where stage='Start' and json_extract(data,'$.file')=?",
            (path.name,),
        ).fetchone()
        if (
            row
            and con.execute(
                "select 1 from events where id=? and stage='Finish'", row
            ).fetchone()
        ):
            break
        time.sleep(2)
    else:
        raise RuntimeError("Missing ranked run")
    run = {
        "trace": [
            json.loads(d)
            for (d,) in con.execute(
                "select data from events where id=? and stage='Propose' order by rowid",
                row,
            )
        ]
    }
    with lab.db() as c:
        if c.execute(
            "select 1 from events where stage='Start' and json_extract(data,'$.file')=?",
            (name + ".py",),
        ).fetchone():
            continue
    calls = iter(run["trace"])

    def replay(prompt, **kw):
        old = next(calls)
        options = prompt.split("Candidate edits:\n")[-1].splitlines()
        choice = next(
            i
            for i, line in enumerate(options)
            if line.partition(": ")[2]
            == old["edit"]["old"] + " -> " + old["edit"]["new"]
        )
        return dict(choice=choice), dict(
            model="cached Llama", input=0, output=0, seconds=0
        )

    lab.ask = replay
    lab.demo(name, 3, True)

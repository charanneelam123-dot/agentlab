"""Export a fixed benchmark only. Never export arbitrary dashboard runs."""

import sqlite3
import json
import hashlib
import sys
from pathlib import Path
from holdout import validate


def collect(tag):
    con = sqlite3.connect(tag + ".db")
    result = {}
    for key, raw in con.execute(
        "select id,data from events where stage='Start' order by rowid"
    ):
        start = json.loads(raw)
        name = Path(start["file"]).stem
        if start.get("origin") or start["budget"] != 3 or name in result:
            continue
        if not name.isidentifier() or not Path("fixtures", name + ".json").exists():
            continue
        events = [
            (at, stage, json.loads(d))
            for at, stage, d in con.execute(
                "select at,stage,data from events where id=? order by rowid", (key,)
            )
        ]
        if events[-1][1] != "Finish":
            continue
        last = events[-1][2]
        item = dict(
            status=last["status"],
            seconds=round(events[-1][0] - events[0][0], 2),
            trace=[],
        )
        for _, stage, d in events:
            if stage == "Mutation":
                item["trace"].append(
                    dict(edit=d["edit"], model="AST search", tokens=0, seconds=0)
                )
            if stage == "Propose":
                item["trace"].append(
                    dict(
                        edit=d["edit"],
                        model=d["model"],
                        tokens=d["input"] + d["output"],
                        seconds=d["seconds"],
                        choices=d.get("choices"),
                    )
                )
            if stage == "Reject" and item["trace"]:
                item["trace"][-1]["reject"] = d["reason"][:200]
            if stage == "Replay" and item["trace"]:
                item["trace"][-1].update(
                    passed=d["passed"], total=d["total"], regressions=d["regressions"]
                )
        if last["status"] == "review":
            src = last["source"]
            assert hashlib.sha256(src.encode()).hexdigest() == last["sha"]
            passed, total = validate(name, src)
            item.update(extra=passed, total=total, sha=last["sha"])
        result[name] = item
    assert len(result) == 10, (tag, len(result))
    Path("docs").mkdir(exist_ok=True)
    Path("docs", ("lab" if tag == "original" else tag) + ".json").write_text(
        json.dumps(result, indent=2, sort_keys=True), encoding="utf8"
    )


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        collect(tag)

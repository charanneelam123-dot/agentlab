import json
import sqlite3
import statistics
from pathlib import Path

hist = [json.loads(x) for x in Path("historical.jsonl").read_text().splitlines()]
con = sqlite3.connect("lab.db")
lines = [
    "# AgentLab benchmark",
    "",
    f"Local llama3.2 · {sum(x['exact'] for x in hist)}/{len(hist)} exact historical replacements · median {statistics.median(x['seconds'] for x in hist):.2f} s per request · {sum(x['input']+x['output'] for x in hist):,} tokens.",
    "",
    "The model received the location and nearby lines. Exact string comparison strips outer whitespace. No historical project test suites were executed.",
    "",
    "## QuixBugs trials",
    "",
    "First trial per standalone strategy plus all hybrid attempts. Wall time includes any local model queueing. Regressions count proposals that broke at least one passing case. A pass means all supplied cases passed.",
    "",
    "| Task | Strategy | Result | Cases passed before / after† | Regressive proposals | Seconds |",
    "|---|---|---|---|---|---|",
]
seen = set()
for key, raw in con.execute(
    "select id,data from events where stage='Start' order by rowid"
):
    start = json.loads(raw)
    if start.get("origin"):
        continue
    mode = (
        "AST"
        if start["budget"] == 0
        else "Hybrid"
        if start.get("fallback")
        else "Model"
    )
    pair = (start["file"], mode)
    if pair in seen and mode != "Hybrid":
        continue
    events = [
        (at, stage, json.loads(d))
        for at, stage, d in con.execute(
            "select at,stage,data from events where id=? order by rowid", (key,)
        )
    ]
    if events[-1][1] != "Finish":
        continue
    seen.add(pair)
    counts = [f"{d['passed']} of {d['total']}" for _, _, d in events if "passed" in d]
    score = counts[0] + " → " + counts[-1] if counts else "Unavailable"
    lines.append(
        f"| {pair[0]} | {mode} | {events[-1][2]['status']} | {score} | {sum(bool(d.get('regressions')) for _,_,d in events)} | {events[-1][0]-events[0][0]:.2f} |"
    )
lines += [
    "",
    "† Last completed replay, or baseline if no candidate ran. Errors are unresolved. Historical and fixture benchmarks overlapped on the same machine. Local electricity and hardware costs were not measured.",
    "",
    "## Historical cases",
    "",
    "Exact matches marked ✓.",
    "",
    ", ".join(x["case"] + (" ✓" if x["exact"] else "") for x in hist),
]
Path("BASELINE.md").write_text("\n".join(lines), encoding="utf8")

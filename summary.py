from pathlib import Path
import json
import statistics

titles = {
    "lab": "Original Llama",
    "numbered": "Numbered Llama",
    "control": "First available",
    "ranked": "Llama ranking",
    "coder": "Qwen ranking",
    "hybrid": "Llama replay + search",
}
runs = {tag: json.loads(Path("docs", tag + ".json").read_text()) for tag in titles}


def passed(x):
    return x.get("extra") == 20


lines = [
    "# What changed when the model chose the edit?",
    "",
    "Llama selected working repairs on six tasks. Trying the first available edit at each step solved two. Both methods saw the same candidate generator and had three attempts. The difference came from gcd, balanced parentheses, longest increasing subsequence and maximum subarray sum.",
    "",
    "| Strategy | Supplied tests | Also passed 20 new cases | First attempt¹ | Median seconds² | Model tokens |",
    "|---|---:|---:|---:|---:|---:|",
]
for tag, group in runs.items():
    rows = list(group.values())
    lines.append(
        f"| {titles[tag]} | {sum(x['status']=='review' for x in rows)}/10 | {sum(map(passed,rows))}/10 | {sum(passed(x) and len(x['trace'])==1 for x in rows)}/10 | {statistics.median(x['seconds'] for x in rows):.1f} | {sum(t['tokens'] for x in rows for t in x['trace']):,} |"
    )
lines += [
    "",
    "¹ One proposal and both test sets passed. ² Times include local queueing, exclude extra validation and come from overlapping runs. The hybrid replays saved decisions, so its time and tokens exclude inference. Hardware cost was not measured.",
    "",
    "| Function | Original | Numbered | First | Llama | Qwen | Hybrid |",
    "|---|---|---|---|---|---|---|",
]
for name in runs["lab"]:

    def result(x):
        return (
            "pass"
            if passed(x)
            else "limit"
            if x["status"] == "error"
            else "miss"
            if x["status"] != "review"
            else "overfit"
        )

    lines.append(
        "| "
        + name
        + " | "
        + " | ".join(result(group[name]) for group in runs.values())
        + " |"
    )
lines += [
    "",
    """## How to read the results

The original prompt requested an old/new pair. Numbering lines and constraining JSON produced one passing patch. Both early versions stopped when the baseline ran out of fuel. Later versions let the agent attempt a repair after fuel exhaustion and still require a full successful replay. Baseline regressions are unknown in that case. The first-available control is the closest comparison for the ranking runs.

The ranking prompt includes the function, a failing example or budget signal and up to 18 proposed edits. The model picks one index at a time. Used edits leave the pool. Candidate rules were developed on these tasks. The fallback explores up to 28 edits after three ranked attempts, sometimes retrying rejected choices. Its two extra wins were binary search and Pascal’s triangle. The additional search costs more executions.

Two failures remained. The two identical empty-list returns in get_factors make a line-only patch ambiguous. The recursive edit-distance task exceeds the instruction budget on a long input. A larger model alone cannot fix these design constraints.

## Limits

This is a development benchmark on ten selected QuixBugs exercises. Public examples may appear in model training data. The deterministic extra cases test new inputs to familiar functions. They do not establish performance on unseen projects. Only accepted patches receive those checks. No training or fine-tuning took place.

A separate [historical diagnostic](BASELINE.md) matched 1 of 100 developer edits exactly. It used a different task and was not rerun with the ranking pipeline. No project-level BugsInPy solve rate is claimed.

## Evidence

See [recorded proposals](docs/), [candidate rules](mutate.py), [extra case generators](holdout.py) and [offline verifier](verify.py). Model identifiers from Ollama were llama3.2 a80c4f17acd5 and qwen2.5-coder:3b f72c60cabf62. Both ran locally at temperature zero and seed 42.""",
]
Path("RESULTS.md").write_text("\n".join(lines), encoding="utf8")

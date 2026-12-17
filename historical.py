from pathlib import Path
import json
import hashlib
import sys
from model import ask


def cases(root):
    files = list(Path(root).glob("projects/*/bugs/*/bug_patch.txt"))
    for p in sorted(
        files,
        key=lambda p: hashlib.sha256(p.relative_to(root).as_posix().encode()).digest(),
    ):
        lines = p.read_text(errors="replace").splitlines()
        old = [
            i
            for i, x in enumerate(lines)
            if x.startswith("-") and not x.startswith("---")
        ]
        if len(old) != 1:
            continue
        i = old[0]
        if (
            not lines[i][1:].strip()
            or i + 1 >= len(lines)
            or not lines[i + 1].startswith("+")
        ):
            continue
        j = i + 1
        while j < len(lines) and lines[j].startswith("+"):
            j += 1
        if j - i > 4:
            continue
        key = p.parents[2].name + "/" + p.parent.name
        context = "\n".join(
            [x for x in lines[max(0, i - 4) : i] if x.startswith(" ")]
            + ["BUG>" + lines[i][1:]]
            + [x for x in lines[j : j + 3] if x.startswith(" ")]
        )
        yield key, context, "\n".join(x[1:] for x in lines[i + 1 : j])


if __name__ == "__main__":
    out = Path("historical.jsonl")
    done = (
        {json.loads(x)["case"] for x in out.read_text().splitlines()}
        if out.exists()
        else set()
    )
    batch = list(cases(sys.argv[1]))[:100]
    assert len(batch) == 100, len(batch)
    for key, c, target in batch:
        if key in done:
            continue
        a, m = ask(
            'Repair the Python line marked BUG>. Return only JSON {"replacement":"corrected line or lines"} without marker or surrounding code.\n'
            + c,
            limit=90,
        )
        pred = str(a.get("replacement", "")).strip()
        with out.open("a") as h:
            h.write(
                json.dumps(
                    dict(case=key, exact=pred == target.strip(), prediction=pred, **m)
                )
                + "\n"
            )

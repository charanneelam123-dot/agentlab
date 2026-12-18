"""Verify published successes offline without querying any model."""

from pathlib import Path
import json
from lab import patch, plan, check, digest
from unittest.mock import patch as mock
from holdout import validate, examples


def verify():
    checked = set()
    # tasks.json contains browser inputs. Require every published strategy by name.
    for strategy in ("lab", "numbered", "control", "ranked", "coder", "hybrid"):
        path = Path("docs", strategy + ".json")
        runs = json.loads(path.read_text())
        assert len(runs) == 10
        for name, run in runs.items():
            if run["status"] != "review":
                assert "extra" not in run
                continue
            src = Path("fixtures", name + ".py").read_text(encoding="utf8")
            cases = [
                json.loads(x)
                for x in Path("fixtures", name + ".json").read_text().splitlines()
                if x.strip()
            ]
            with mock("lab.emit"):
                state = plan(dict(fn=name, src=src, issue=""))
            candidate = patch(state, run["trace"][-1]["edit"])
            assert digest(candidate) == run["sha"], name
            if run["sha"] in checked:
                continue
            more = examples(name)
            assert len(more) == 20 and all(a != b for a, _ in cases for b, _ in more)
            assert all(x["ok"] for x in check(candidate, name, cases)), name
            assert validate(name, candidate) == (run["extra"], run["total"]), name
            checked.add(run["sha"])
    print("Verified unique patches:", len(checked))


if __name__ == "__main__":
    verify()

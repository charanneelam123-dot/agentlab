"""Same candidate menu and budget. Always try the first remaining edit."""

import os
from pathlib import Path
import lab


os.environ["LAB_STRATEGY"] = "ranked"
os.environ["LAB_DB"] = "control.db"


def first(prompt, **kw):
    if "choice" not in kw["schema"]["properties"]:
        return {}, dict(model="none", seconds=0, input=0, output=0)
    return dict(choice=0), dict(model="none", seconds=0, input=0, output=0)


lab.ask = first
for p in sorted(Path("fixtures").glob("*.py")):
    lab.demo(p.stem, 3, False)

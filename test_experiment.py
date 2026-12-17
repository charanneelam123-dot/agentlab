import unittest
from pathlib import Path
from unittest.mock import patch
import json
import lab
from holdout import examples


class ExperimentTests(unittest.TestCase):
    def test_extra_inputs_never_repeat_supplied_cases(self):
        for p in Path("fixtures").glob("*.json"):
            old = [json.loads(x)[0] for x in p.read_text().splitlines() if x.strip()]
            new = examples(p.stem)
            self.assertEqual(len(new), 20)
            self.assertEqual(len({json.dumps(x) for x, y in new}), 20)
            self.assertTrue(all(x not in old for x, y in new))

    def test_choice_removed_before_retry(self):
        s = dict(
            src="def f(x):\n    return x == 1\n",
            bounds=(1, 2),
            fn="f",
            attempt=0,
            context="f",
            failure="wrong value",
        )
        with patch("lab.emit"), patch("lab.ask", return_value=({"choice": 0}, {})):
            a = lab.rank(s)
            b = lab.rank(a)
            self.assertNotEqual(a["edit"], b["edit"])

    def test_runtime_error_cannot_be_a_fix(self):
        s = dict(
            src="def f(x):\n    return x\n",
            bounds=(1, 2),
            edit=dict(old="return x", new="return x+1"),
            file="f.py",
            attempt=1,
            budget=1,
        )
        with patch("lab.emit"), patch("lab.evaluate", side_effect=RuntimeError("trap")):
            self.assertEqual(lab.review(s)["status"], "failed")

    def test_passing_baseline_stops_early(self):
        s = dict(
            src="def f(x):\n    return x\n",
            fn="f",
            issue="",
            cases=[[[1], 1]],
            budget=3,
            fallback=True,
        )
        with patch("lab.emit"), patch("lab.ask") as ask:
            self.assertEqual(lab.graph.invoke(s)["status"], "unreproduced")
            ask.assert_not_called()

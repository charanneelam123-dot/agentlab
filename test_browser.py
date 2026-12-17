import json
from pathlib import Path
import unittest
import browser_engine as engine


class BrowserRepairTests(unittest.TestCase):
    def test_repair(self):
        data = json.loads(Path("docs/tasks.json").read_text())["gcd"]
        for mode in ["order", "learned"]:
            baseline = json.loads(engine.start(data, mode))
            self.assertLess(baseline["passed"], baseline["total"])
            for i in range(len(baseline["options"])):
                result = json.loads(engine.attempt(i))
                if result.get("verified") == 20:
                    break
            self.assertEqual(result.get("verified"), 20)
            self.assertEqual(result["broken"], 0)

    def test_budget(self):
        engine.name = "spin"
        good, why = engine.test("def spin():\n    while True:\n        pass", [[[], 0]])
        self.assertFalse(good)
        self.assertIn("TimeoutError", why)

import unittest
from unittest.mock import patch as mock
import lab
import github_flow
import server
from fastapi.testclient import TestClient


class Tests(unittest.TestCase):
    def test_sandbox(self):
        self.assertTrue(lab.check("def f(): return 12", "f", [[[], 12]])[0]["ok"])
        self.assertFalse(
            lab.check("def f():return open('lab.db').read()", "f", [[[], None]])[0][
                "ok"
            ]
        )

    def test_guard(self):
        s = dict(src="def f():\n    return 1\n", bounds=(1, 2))
        for line in ["return 2\nprint(1)", 'return open("x")', "return 1"]:
            with self.assertRaises(ValueError):
                lab.patch(s, dict(old="return 1", new=line))

    def test_dashboard(self):
        c = TestClient(server.app)
        self.assertEqual(c.get("/").status_code, 200)
        self.assertEqual(c.post("/run/gcd").status_code, 403)

    def test_gate(self):
        with mock("github_flow.api") as api:
            with self.assertRaises(ValueError):
                github_flow.publish("unknown", "123")
            api.assert_not_called()

    def test_fallback(self):
        with mock.dict(lab.os.environ, LAB_STRATEGY="numbered"), mock("lab.emit"), mock(
            "lab.ask", return_value=({"old": "return 0", "new": "return 1"}, {})
        ):
            s = dict(
                id="test",
                src="def f(x):\n    return x < 2\n",
                cases=[[[1], True], [[2], True], [[3], False]],
                fn="f",
                file="f.py",
                issue="boundary",
                attempt=0,
                budget=1,
                fallback=True,
            )
            result = lab.graph.invoke(s)
            self.assertEqual(result["status"], "review")
            self.assertEqual(result["method"], "mutation")

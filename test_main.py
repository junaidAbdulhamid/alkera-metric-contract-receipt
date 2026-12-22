import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ContractReceiptTests(unittest.TestCase):
    def setUp(self):
        self.demo = json.loads((ROOT / "demo.json").read_text())

    def cli(self, value):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(value if isinstance(value, str) else json.dumps(value))
            proc = subprocess.run([sys.executable, "-B", str(ROOT / "main.py"), str(path)],
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.stderr, "")
            return proc.returncode, json.loads(proc.stdout), proc.stdout

    def test_demo(self):
        code, report, _ = self.cli(self.demo)
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"], {"compatible": 1, "incompatible": 2, "missing_metric": 1, "missing_requirements": 1})
        self.assertEqual(report["consumer_coverage"], {"declared": 5, "with_requirements": 4})
        self.assertEqual(report["impacted_consumers"], ["inventory_snapshot", "monthly_sales", "returns_dashboard", "weekly_report"])

    def test_order_invariance(self):
        modified = copy.deepcopy(self.demo)
        for key in ("metrics", "expected_consumers", "requirements"):
            modified[key].reverse()
        self.assertEqual(self.cli(self.demo), self.cli(modified))

    def test_pass(self):
        self.demo["expected_consumers"] = ["daily_summary"]
        self.demo["requirements"] = self.demo["requirements"][:1]
        code, report, _ = self.cli(self.demo)
        self.assertEqual(code, 0)
        self.assertEqual(report["decision"], "PASS")

    def test_grain_difference(self):
        self.demo["requirements"][0]["contract"]["grain"] = "week"
        _, report, _ = self.cli(self.demo)
        self.assertEqual(report["results"][0]["differences"], [{"field": "grain", "required": "week", "proposed": "day"}])

    def test_empty_metrics(self):
        self.demo["metrics"] = []
        code, report, _ = self.cli(self.demo)
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"]["missing_metric"], 4)

    def test_empty_requirements(self):
        self.demo["requirements"] = []
        code, report, _ = self.cli(self.demo)
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"]["missing_requirements"], 5)

    def test_invalid_inputs(self):
        cases = [
            ("metrics", self.demo["metrics"] * 2),
            ("requirements", self.demo["requirements"] * 2),
            ("expected_consumers", self.demo["expected_consumers"] * 2),
            ("expected_consumers", []),
            ("expected_consumers", ["other"]),
            ("metrics", [{"metric": "x", "contract": {"unit": "x", "grain": "x"}}]),
            ("metrics", [{"metric": True, "contract": {"unit": "x", "grain": "x", "aggregation": "sum"}}]),
            ("proposal_revision", " "),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.assertEqual(self.cli({**self.demo, key: value})[0], 2)

    def test_bad_json(self):
        for value in ("{", '{"x": 1, "x": 2}', "null"):
            with self.subTest(value=value):
                self.assertEqual(self.cli(value)[0], 2)


if __name__ == "__main__":
    unittest.main()

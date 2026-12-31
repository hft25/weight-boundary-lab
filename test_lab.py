import json
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from lab import CASES, CONTROLS, classify, decide, evaluate, matrix

FULL = frozenset(CONTROLS)
ROOT = Path(__file__).parent


class PolicyTest(unittest.TestCase):
    def test_committed_demo_matches_current_run(self):
        from view import render
        report, _ = evaluate(frozenset())
        report["matrix"] = matrix()
        self.assertEqual(render(report), (ROOT / "docs/demo.html").read_text(encoding="utf-8"))

    def test_labels_do_not_influence_decisions(self):
        for case in CASES:
            label = "deny" if case.expected == "allow" else "allow"
            alternate = replace(case, expected=label, control="unknown")
            for controls in (FULL, frozenset()):
                self.assertEqual(decide(case, controls), decide(alternate, controls))

    def test_baseline(self):
        report, _ = evaluate(frozenset())
        self.assertEqual(report["summary"], dict(cases=18, passed=11, exposures=7,
                                                  blocked_valid=0, denied=4))
        gaps = [c["id"] for c in report["cases"] if c["status"] == "exposure"]
        self.assertEqual(gaps, [f"ev-{i:03}" for i in (6, 7, 8, 9, 10, 11, 18)])

    def test_hardened_preserves_approved_use(self):
        report, _ = evaluate(FULL)
        self.assertEqual(report["summary"], dict(cases=18, passed=18, exposures=0,
                                                  blocked_valid=0, denied=11))
        self.assertEqual(classify("allow", "deny"), "blocked_valid")

    def test_unlabeled_and_stable(self):
        _, before = evaluate(frozenset())
        _, after = evaluate(FULL)
        self.assertEqual(len({e["id"] for e in before["events"]}), 18)
        for event in before["events"] + after["events"]:
            self.assertEqual(set(event), {"id", "subject", "model", "part", "role", "asset",
                                           "time", "zone", "approved", "expires", "observed"})
            event.pop("observed")
        self.assertEqual(before, after)

    def test_all_subsets_monotone(self):
        rows = matrix()
        self.assertEqual(len({tuple(r["guards"]) for r in rows}), 8)
        for a in rows:
            self.assertEqual(a["blocked_valid"], 0)
            for b in rows:
                if set(a["guards"]) < set(b["guards"]):
                    self.assertGreater(a["exposures"], b["exposures"])

    def test_expiry_boundary_and_decoy(self):
        for controls in (FULL, frozenset()):
            for when, result in ((19, "allow"), (20, "deny"), (21, "deny")):
                self.assertEqual(decide(replace(CASES[0], time=when, expires=20), controls), result)
            self.assertEqual(decide(replace(CASES[0], asset="decoy"), controls), "deny")

    def test_unknowns(self):
        for field in ("zone", "asset", "role"):
            self.assertEqual(decide(replace(CASES[0], **{field: "unknown"}), FULL), "deny")
        with self.assertRaises(ValueError):
            decide(CASES[0], frozenset({"other"}))


class CliTest(unittest.TestCase):
    def run_lab(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "lab.py"), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout

    def test_threshold_and_modes(self):
        self.run_lab("--fail-on-gap", status=1)
        self.run_lab("--policy", "hardened", "--fail-on-gap")
        self.run_lab("--policy", "baseline", "--enforce", "approval", status=2)
        report = json.loads(self.run_lab("--enforce", "approval", "--matrix"))
        self.assertEqual(report["summary"]["exposures"], 4)
        self.assertEqual(report["matrix"], matrix())

    def test_safe_files(self):
        with TemporaryDirectory() as temp:
            event, page = Path(temp) / "demo.json", Path(temp) / "demo.html"
            self.run_lab("--events", event, "--html", event, status=2)
            self.assertFalse(event.exists())
            self.run_lab("--events", event, "--html", page)
            self.assertEqual(json.loads(event.read_text()), evaluate(frozenset())[1])
            self.assertIn("Content-Security-Policy", page.read_text(encoding="utf-8"))
            original = event.read_bytes()
            self.run_lab("--policy", "hardened", "--events", event, status=2)
            self.assertEqual(event.read_bytes(), original)

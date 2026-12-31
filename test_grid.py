import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import lab
from coverage_grid import inspect_grid


FULL = frozenset(lab.CONTROLS)


class GridTests(unittest.TestCase):
    def test_unique_cases_and_boundary_times(self):
        with patch("lab.decide", wraps=lab.decide) as judge:
            report = inspect_grid(FULL)
        cases = [call.args[0] for call in judge.call_args_list]
        coordinates = {(c.role, c.asset, c.zone, c.approved, c.time - c.expires) for c in cases}
        self.assertEqual(len(cases), 108)
        self.assertEqual(len(coordinates), 108)
        self.assertEqual({row[-1] for row in coordinates}, {-1, 0, 1})
        self.assertEqual(report["passed"], 108)

    def test_baseline_breakdown(self):
        report = inspect_grid(frozenset())
        self.assertEqual(report["total"], 108)
        self.assertEqual(report["passed"], 88)
        for axis, counts in {
            "by_asset": {"code": 10, "weights": 10, "decoy": 0},
            "by_expiry": {"before": 20, "equal": 0, "after": 0},
            "by_role": {"reviewer": 6, "runtime": 7, "publisher": 7},
        }.items():
            for name, errors in counts.items():
                self.assertEqual(report[axis][name], dict(total=36, passed=36 - errors,
                                                           exposures=errors, blocked_valid=0))

    def test_all_control_combinations(self):
        least, isolation, approval = lab.CONTROLS
        for subset, errors in [
            ([], 20), ([least], 8), ([isolation], 8), ([approval], 14),
            ([least, isolation], 2), ([least, approval], 4), ([isolation, approval], 5),
            (lab.CONTROLS, 0),
        ]:
            with self.subTest(subset=subset):
                result = inspect_grid(frozenset(subset))
                self.assertEqual((result["exposures"], result["blocked_valid"]), (errors, 0))

    def test_reference_detects_both_kinds_of_fault(self):
        with patch("lab.decide", return_value="deny"):
            blocked = inspect_grid(FULL)
        self.assertEqual(blocked["blocked_valid"], 4)
        self.assertEqual(blocked["exposures"], 0)
        with patch("lab.decide", return_value="allow"):
            exposed = inspect_grid(FULL)
        self.assertEqual(exposed["exposures"], 104)
        self.assertEqual(exposed["by_expiry"]["equal"]["exposures"], 36)
        self.assertEqual(exposed["blocked_valid"], 0)

    def test_grid_only_failure_is_gated_and_keeps_scripted_cases_intact(self):
        decide = lab.decide

        def faulty(case, guards):
            return decide(case, guards) if case in lab.CASES else "deny"

        output = io.StringIO()
        expected, _ = lab.evaluate(FULL)
        with patch("lab.decide", side_effect=faulty), redirect_stdout(output):
            status = lab.main(["--policy", "hardened", "--coverage", "--fail-on-gap"])
        self.assertEqual(status, 1)
        report = json.loads(output.getvalue())
        self.assertEqual(report.pop("coverage")["blocked_valid"], 4)
        self.assertEqual(report, expected)

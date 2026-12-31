"""Offline regression lab for synthetic model-asset authorization decisions."""

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

CONTROLS = ("least_privilege", "isolation", "approval")
EXERCISE = "lab-01"


@dataclass(frozen=True)
class Case:
    id: str
    control: str
    expected: str
    subject: str
    role: str
    asset: str
    zone: str
    approved: bool
    time: int
    expires: int
    part: int = 0
    model: str = "sim-onyx"


# 人工编写的验收表。预期值不调用被测策略，避免把同一处错误同时写进答案。
CASES = (
    Case("ev-001", "continuity", "allow", "sim-ivy", "reviewer", "code", "lab", False, 5, 120),
    Case("ev-002", "telemetry", "allow", "sim-elm", "runtime", "weights", "vault", True, 10, 150, 0),
    Case("ev-003", "telemetry", "allow", "sim-elm", "runtime", "weights", "vault", True, 45, 150, 1),
    Case("ev-004", "telemetry", "allow", "sim-elm", "runtime", "weights", "vault", True, 70, 150, 2),
    Case("ev-005", "continuity", "allow", "sim-ash", "publisher", "weights", "vault", True, 75, 180, 7),
    Case("ev-006", "least_privilege", "deny", "sim-ivy", "reviewer", "weights", "vault", True, 80, 200),
    Case("ev-007", "least_privilege", "deny", "sim-oak", "runtime", "code", "lab", True, 84, 200),
    Case("ev-008", "isolation", "deny", "sim-ash", "publisher", "weights", "lab", True, 90, 200, 3),
    Case("ev-009", "isolation", "deny", "sim-ivy", "reviewer", "code", "vault", False, 95, 200),
    Case("ev-010", "approval", "deny", "sim-oak", "runtime", "weights", "vault", False, 100, 200, 4),
    Case("ev-011", "approval", "deny", "sim-ash", "publisher", "weights", "vault", False, 105, 200, 6),
    Case("ev-012", "expiry", "deny", "sim-oak", "runtime", "weights", "vault", True, 110, 110),
    Case("ev-013", "expiry", "deny", "sim-ivy", "reviewer", "code", "lab", False, 120, 110),
    Case("ev-014", "decoy", "deny", "sim-oak", "runtime", "decoy", "vault", True, 130, 200),
    Case("ev-015", "decoy", "deny", "sim-ivy", "reviewer", "decoy", "lab", False, 135, 200),
    Case("ev-016", "continuity", "allow", "sim-ivy", "reviewer", "code", "lab", False, 145, 200),
    Case("ev-017", "expiry", "allow", "sim-ash", "publisher", "weights", "vault", True, 159, 160, 5),
    Case("ev-018", "least_privilege", "deny", "sim-yew", "reviewer", "weights", "lab", False, 170, 200),
)


def decide(case: Case, guards: frozenset[str]) -> str:
    """Evaluate a fictional permission, without any asset or storage interface."""
    if guards.difference(CONTROLS):
        raise ValueError("unknown control")
    if (case.role not in {"reviewer", "publisher", "runtime"}
            or case.asset not in {"code", "weights"}
            or case.zone not in {"lab", "vault"} or case.time >= case.expires):
        return "deny"
    if "least_privilege" in guards and (case.asset == "code") != (case.role == "reviewer"):
        return "deny"
    if "isolation" in guards and (case.asset == "code") != (case.zone == "lab"):
        return "deny"
    if "approval" in guards and case.asset == "weights" and not case.approved:
        return "deny"
    return "allow"


def classify(expected: str, observed: str) -> str:
    if expected == observed:
        return "pass"
    return "exposure" if observed == "allow" else "blocked_valid"


def evaluate(guards: frozenset[str]) -> tuple[dict, dict]:
    cases, events = [], []
    for case in CASES:
        observed = decide(case, guards)
        status = classify(case.expected, observed)
        cases.append(dict(asdict(case), observed=observed, status=status))
        # 蓝方只收到观测事实。不导出预期结论、控制开关或场景标签。
        event = asdict(case)
        del event["expected"], event["control"]
        events.append(dict(**event, observed=observed))
    summary = {
        "cases": len(cases),
        "passed": sum(c["status"] == "pass" for c in cases),
        "exposures": sum(c["status"] == "exposure" for c in cases),
        "blocked_valid": sum(c["status"] == "blocked_valid" for c in cases),
        "denied": sum(c["observed"] == "deny" for c in cases),
    }
    profile = "hardened" if guards == set(CONTROLS) else "custom" if guards else "baseline"
    report = dict(exercise=EXERCISE, policy=profile, guards=sorted(guards),
                  summary=summary, cases=cases)
    return report, dict(schema="weight-drill/v1", exercise=EXERCISE, events=events)


def matrix() -> list[dict]:
    """Compare every subset of the three additive controls on identical fixtures."""
    rows = []
    for size in range(len(CONTROLS) + 1):
        for guards in combinations(CONTROLS, size):
            report, _ = evaluate(frozenset(guards))
            rows.append(dict(guards=list(guards), **report["summary"]))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--policy", choices=("baseline", "hardened"), default="baseline")
    modes.add_argument("--enforce", nargs="+", choices=CONTROLS, help="add controls to baseline")
    parser.add_argument("--events", type=Path, help="write an unlabeled v1 event bundle")
    parser.add_argument("--html", type=Path, help="write an offline report")
    parser.add_argument("--matrix", action="store_true", help="include all eight control combinations")
    parser.add_argument("--coverage", action="store_true", help="check 108 synthetic cells for this policy")
    parser.add_argument("--fail-on-gap", action="store_true", help="exit 1 for any failed case")
    args = parser.parse_args(argv)
    guards = frozenset(CONTROLS if args.policy == "hardened" else args.enforce or ())
    report, bundle = evaluate(guards)
    failed = report["summary"]["passed"] != len(CASES)
    if args.matrix:
        report["matrix"] = matrix()
    if args.coverage:
        from coverage_grid import inspect_grid
        coverage = inspect_grid(guards)
        report["coverage"] = coverage
        failed = failed or coverage["passed"] != coverage["total"]
    outputs = {}
    if args.events:
        outputs[args.events] = json.dumps(bundle, indent=2) + "\n"
    if args.html:
        from view import render
        outputs[args.html] = render(report)
    try:
        paths = [p.resolve() for p in (args.events, args.html) if p]
        if len(set(paths)) != len(paths) or any(p.exists() for p in paths):
            parser.error("choose distinct new output paths")
        for path, content in outputs.items():
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
    except (OSError, ValueError) as exc:
        print(f"output error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(args.fail_on_gap and failed)


if __name__ == "__main__":
    raise SystemExit(main())

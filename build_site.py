"""Rebuild the static exercise data for GitHub Pages using only built-in cases."""

import argparse
import json
from pathlib import Path

from coverage_grid import inspect_grid
from lab import CONTROLS, evaluate

ROOT = Path(__file__).resolve().parent


def scenarios() -> dict:
    # 4/2/1 分别表示角色、区域、审批。链接只传方案编号。
    records = {}
    for profile in range(8):
        guards = frozenset(g for bit, g in zip((4, 2, 1), CONTROLS) if profile & bit)
        report, bundle = evaluate(guards)
        grid = inspect_grid(guards)
        records[str(profile)] = dict(
            summary=report["summary"], coverage=grid,
            observed=[e["observed"] for e in bundle["events"]],
        )
        if profile == 0:
            cases = [{k: v for k, v in c.items() if k not in ("observed", "status")}
                     for c in report["cases"]]
    return dict(profiles=records, cases=cases, exercise=bundle["exercise"], schema=bundle["schema"])


def build() -> str:
    # 仅写入演练数据，禁止在页面构建过程中读取外部日志或配置。
    data = json.dumps(scenarios(), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return '"use strict";\nconst DRILL = ' + data.replace("<", "\\u003c") + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if published results are stale")
    args = parser.parse_args()
    path = ROOT / "docs" / "data.js"
    expected = build()
    if args.check:
        if not path.is_file() or path.read_text(encoding="utf-8") != expected:
            parser.error("run python build_site.py to refresh docs/data.js")
        print("Published exercise data matches the Python engine.")
    else:
        path.write_text(expected, encoding="utf-8", newline="\n")

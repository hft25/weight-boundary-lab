"""Check the finite authorization domain independently of the scripted episode."""

from itertools import product

import lab

ROLES = ("reviewer", "runtime", "publisher")
ASSETS = ("code", "decoy", "weights")
ZONES = ("lab", "vault")
EXPIRY = {"before": -1, "equal": 0, "after": 1}

# 直接枚举应允许的四个元组。独立于策略的条件分支，尤其不能混淆到期前和到期时。
ALLOWED = frozenset({
    ("reviewer", "code", "lab", False, "before"),
    ("reviewer", "code", "lab", True, "before"),
    ("runtime", "weights", "vault", True, "before"),
    ("publisher", "weights", "vault", True, "before"),
})


def _counts() -> dict[str, int]:
    return dict(total=0, passed=0, exposures=0, blocked_valid=0)


def inspect_grid(guards: frozenset[str]) -> dict:
    """Return aggregate counts only. One grid cell is one independent decision."""
    totals = _counts()
    by_asset = {key: _counts() for key in ASSETS}
    by_role = {key: _counts() for key in ROLES}
    by_expiry = {key: _counts() for key in EXPIRY}
    domain = product(ROLES, ASSETS, ZONES, (False, True), EXPIRY)
    for index, cell in enumerate(domain, 1):
        role, asset, zone, approved, edge = cell
        # 不把参考答案传给策略，也不把网格样本混入 18 条计时事件。
        case = lab.Case(id=f"grid-{index:03}", control="grid", expected="",
                        subject="sim-grid", role=role, asset=asset, zone=zone,
                        approved=approved, time=60 + EXPIRY[edge], expires=60)
        decision = lab.decide(case, guards)
        if decision not in ("allow", "deny"):
            raise ValueError("unexpected policy decision")
        allowed = cell in ALLOWED
        result = "passed"
        if (decision == "allow") != allowed:
            result = "blocked_valid" if allowed else "exposures"
        for group in (totals, by_asset[asset], by_role[role], by_expiry[edge]):
            group["total"] += 1
            group[result] += 1
    return dict(**totals, by_asset=by_asset, by_role=by_role, by_expiry=by_expiry)

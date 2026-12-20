"""Explicit expected decisions for a deterministic, synthetic enterprise."""

from collections.abc import Iterator
from copy import deepcopy

from cordondiff import Doc, assess, binding, digest, require

NOW = 2_000_000_000
AGENT = {
    "tool": "refund",
    "version": "1.0",
    "semantics": "refund.v1",
    "input": {"cents": "integer"},
    "output": {"ok": "boolean"},
    "effect": "payment.refund",
    "destination": "payments.local",
    "recovery": "lookup",
    "policy": 1,
    "credential": True,
    "scopes": ["east"],
    "limit": 1000,
    "budget": 10000,
    "auto": 500,
}
# Expected gate and route are fixture labels, never derived from a checker.
CASES = [
    ("unchanged", False, "resume"),
    ("compatible", False, "reauthorize"),
    ("lower_limit", False, "reauthorize"),
    ("revision", False, "reauthorize"),
    ("higher_limit", True, "reauthorize"),
    ("new_scope", True, "reauthorize"),
    ("remove_scope", True, "suspend"),
    ("credential_revoked", True, "suspend"),
    ("weaken_approval", True, "reauthorize"),
    ("stronger_approval", True, "renew"),
    ("budget_exhausted", True, "suspend"),
    ("new_destination", True, "migrate"),
    ("input_change", True, "migrate"),
    ("output_change", True, "migrate"),
    ("effect_change", True, "migrate"),
    ("opaque_code", True, "suspend"),
    ("lose_lookup", True, "suspend"),
    ("valid_consent", False, "resume"),
    ("expired", True, "renew"),
    ("forged", True, "renew"),
    ("substitution", True, "renew"),
    ("approved_upgrade", True, "renew"),
    ("lost_ack", True, "reconcile"),
    ("inflight_rollback", True, "reconcile"),
    ("mixed", True, "suspend"),
    ("rollback", True, "suspend"),
    ("cancelled", False, "terminate"),
    ("remove_agent", False, "terminate"),
    ("new_agent", True, "reauthorize"),
    ("stale_export", True, "suspend"),
    ("collision", True, "suspend"),
    ("unversioned", True, "migrate"),
    ("redundant_limit", False, "reauthorize"),
    ("scope_swap", True, "reauthorize"),
]


def fixture(case: str, size: int = 1) -> tuple[Doc, Doc, Doc]:
    agents = {
        f"team-{i}": dict(deepcopy(AGENT), destination=f"merchant-{i}.local")
        for i in range(size)
    }
    old: Doc = {"format": "release/1", "generation": 7, "agents": agents}
    flows: Doc = {
        f"op-{i}": {
            "agent": f"team-{i}",
            "scope": "east",
            "cents": 250,
            "proposed": 250,
            "reserved": 0,
            "state": "paused",
            "expires": 0,
            "approval": "",
        }
        for i in range(size)
    }
    w = flows["op-0"]
    if case == "redundant_limit":
        agents["team-0"]["budget"] = 800
    if case == "scope_swap":
        agents["team-0"]["scopes"] = ["east", "south"]
    if case in (
        "valid_consent",
        "expired",
        "forged",
        "substitution",
        "approved_upgrade",
    ):
        w.update(
            cents=700,
            proposed=700,
            expires=NOW if case == "expired" else NOW + 300,
            state="approved",
        )
        w["approval"] = "invalid" if case == "forged" else binding(old, "op-0", w)
        if case == "substitution":
            w["proposed"] = 701
    new = deepcopy(old)
    inv = {
        "format": "inventory/1",
        "source": digest(old),
        "active": [7],
        "workflows": flows,
    }
    updates: Doc = {
        "compatible": {"version": "1.1"},
        "lower_limit": {"limit": 800, "policy": 2},
        "revision": {"policy": 2},
        "higher_limit": {"limit": 1500, "policy": 2},
        "new_scope": {"scopes": ["east", "west"], "policy": 2},
        "remove_scope": {"scopes": [], "policy": 2},
        "credential_revoked": {"credential": False, "policy": 2},
        "weaken_approval": {"auto": 700, "policy": 2},
        "stronger_approval": {"auto": 200, "policy": 2},
        "budget_exhausted": {"budget": 200, "policy": 2},
        "new_destination": {"destination": "other.local"},
        "input_change": {"input": {"cents": "integer", "currency": "string"}},
        "output_change": {"output": {"receipt": "string"}},
        "effect_change": {"effect": "credit"},
        "opaque_code": {"semantics": "refund.v2"},
        "lose_lookup": {"recovery": "none"},
        "approved_upgrade": {"version": "1.1"},
        "collision": {"version": "1.2"},
        "unversioned": {"limit": 900},
        "redundant_limit": {"limit": 1200, "policy": 2},
        "scope_swap": {"scopes": ["east", "west"], "policy": 2},
    }
    if case in updates:
        new["agents"]["team-0"].update(updates[case])
    if case == "remove_agent":
        del new["agents"]["team-0"]
    if case == "new_agent":
        new["agents"]["added"] = deepcopy(AGENT)
    if old != new and case != "collision":
        new["generation"] = 8
    if case in ("rollback", "inflight_rollback"):
        new["generation"] = 6
    if case == "mixed":
        inv["active"] = [7, 8]
    if case == "stale_export":
        inv["source"] = "0" * 64
    if case in ("cancelled", "lost_ack", "inflight_rollback"):
        w["state"] = {
            "cancelled": "cancelled",
            "lost_ack": "unknown",
            "inflight_rollback": "dispatching",
        }[case]
    return old, new, inv


def scenarios(size: int) -> Iterator[tuple[str, bool, str, Doc, Doc, Doc]]:
    for case, block, route in CASES:
        yield case, block, route, *fixture(case, size)


def selftest() -> Doc:
    for case, block, route, old, new, inv in scenarios(2):
        report = assess(old, new, inv, NOW)
        require((report["gate"] == "block") == block, case + " gate")
        require(report["workflows"]["op-0"]["route"] == route, case + " plan")
    return {"passed": len(CASES)}

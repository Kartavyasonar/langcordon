import itertools
import json
import subprocess
import sys
from copy import deepcopy

import pytest

from cordon_adapter import checked_refund, mcp_contract
from cordon_cases import AGENT, NOW, fixture, selftest
from cordondiff import assess, compare_agent, digest, read


def test_table() -> None:
    assert selftest()["passed"] >= 34


def test_exhaustive() -> None:
    # Independent enumeration of both decision sets on a bounded integer domain.
    policies = [
        dict(AGENT, limit=x, budget=y, auto=z)
        for x, y, z in itertools.product(range(4), repeat=3)
    ]

    def grants(p: dict) -> set:
        return {
            (x, b, auto)
            for x in range(1, 4)
            for b in range(4)
            for auto in (False, True)
            if x <= p["limit"]
            and x + b <= p["budget"]
            and (not auto or x + b <= p["auto"])
        }

    for a, b in itertools.product(policies, repeat=2):
        labels = compare_agent(a, dict(b, policy=2))["labels"]
        assert ("security expansion" in labels) == bool(grants(b) - grants(a))
        assert ("security restriction" in labels) == bool(grants(a) - grants(b))


def test_fail_closed(tmp_path) -> None:
    path = tmp_path / "bad"
    path.write_text('{"policy":1,"policy":2}')
    with pytest.raises(ValueError):
        read(str(path))
    old, new, snapshot = fixture("unchanged")
    for key, value in (("auto", True), ("limit", -1), ("code", "custom")):
        candidate = deepcopy(new)
        candidate["agents"]["team-0"][key] = value
        with pytest.raises(ValueError):
            assess(old, candidate, snapshot)


def test_boundaries() -> None:
    old, new, inv = fixture("valid_consent")
    w = inv["workflows"].pop("op-0")
    inv["workflows"]["copy"] = w
    assert assess(old, new, inv, NOW)["workflows"]["copy"]["route"] == "renew"
    inv["source"] = digest({})
    w["state"] = "unknown"
    assert assess(old, new, inv, NOW)["workflows"]["copy"]["route"] == "reconcile"
    with pytest.raises(PermissionError):
        checked_refund(*fixture("unchanged"), "op-0", "team-0", "west")


def test_cli() -> None:
    prefix = [sys.executable, "cordondiff.py", "verify-release", "release.json"]
    for path, code in (("release.json", 0), ("expansion.json", 1), ("limit.json", 2)):
        out = subprocess.run(
            [*prefix, path, "inventory.json", "--json"],
            capture_output=True,
            check=False,
        )
        assert out.returncode == code
        assert json.loads(out.stdout)["gate"] == ("pass" if code == 0 else "block")
    assert assess(*fixture("higher_limit"), block_expansion=False)["gate"] == "pass"


def test_mcp() -> None:
    def shape(key: str, kind: str) -> dict:
        return {
            "type": "object",
            "properties": {key: {"type": kind}},
            "required": [key],
            "additionalProperties": False,
        }

    tool = {
        "name": "refund",
        "inputSchema": shape("cents", "integer"),
        "outputSchema": shape("ok", "boolean"),
    }
    assert mcp_contract(tool)["input"] == AGENT["input"]
    with pytest.raises(ValueError):
        mcp_contract(
            dict(tool, inputSchema=dict(shape("cents", "integer"), required=[]))
        )


def test_extra_arguments_hold() -> None:
    old, _, inv = fixture("unchanged")
    old["agents"]["team-0"]["input"]["currency"] = "string"
    inv["source"] = digest(old)
    assert assess(old, old, inv)["workflows"]["op-0"]["route"] == "suspend"

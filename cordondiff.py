"""Offline release assurance. No runtime credentials or dispatch authority."""

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

Doc = dict[str, Any]
POLICY = ("scopes", "credential", "limit", "budget", "auto")
CONTRACT = ("tool", "input", "output", "destination", "effect")
PENDING = {"dispatching", "unknown"}
SAFE = {"resume", "reauthorize", "terminate"}


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def unique(items: list[tuple[str, Any]]) -> Doc:
    require(len(items) == len(dict(items)), "duplicate JSON key")
    return dict(items)


def read(path: str) -> Doc:
    return dict_checked(
        json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)
    )


def dict_checked(value: Any) -> Doc:
    if not isinstance(value, dict):
        raise TypeError("expected object")
    return value


def digest(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def keys(obj: Any, fields: str) -> None:
    require(set(dict_checked(obj)) == set(fields.split()), "expected exactly " + fields)


def number(x: Any, low: int = 0, high: int = 10000) -> bool:
    return type(x) is int and low <= x <= high


def name(x: Any) -> bool:
    return isinstance(x, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", x) is not None


def release(doc: Doc) -> None:
    keys(doc, "format generation agents")
    require(
        doc["format"] == "release/1" and number(doc["generation"], 1, 2**53),
        "release version",
    )
    for agent, a in dict_checked(doc["agents"]).items():
        require(name(agent), "agent identity")
        keys(
            a,
            "tool version semantics input output destination effect recovery policy scopes credential limit budget auto",
        )
        require(
            all(
                name(a[k])
                for k in ("tool", "version", "semantics", "effect", "destination")
            ),
            agent + " tool",
        )
        require(
            a["recovery"] in ("none", "lookup", "idempotent", "compensate"),
            agent + " recovery",
        )
        for side in ("input", "output"):
            schema = dict_checked(a[side])
            require(
                all(
                    name(k) and v in ("integer", "string", "boolean")
                    for k, v in schema.items()
                ),
                agent + " schema",
            )
        require(a["input"].get("cents") == "integer", "integer cents required")
        scopes = a["scopes"]
        require(
            isinstance(scopes, list)
            and all(map(name, scopes))
            and scopes == sorted(set(scopes)),
            "use sorted unique scopes",
        )
        require(
            type(a["credential"]) is bool
            and number(a["policy"], 1, 2**53)
            and all(number(a[k]) for k in ("limit", "budget", "auto")),
            agent + " policy",
        )


def inventory(doc: Doc) -> None:
    keys(doc, "format source active workflows")
    require(
        doc["format"] == "inventory/1"
        and isinstance(doc["source"], str)
        and re.fullmatch("[0-9a-f]{64}", doc["source"]) is not None,
        "invalid source digest",
    )
    active = doc["active"]
    require(
        isinstance(active, list)
        and len(active) > 0
        and all(number(x, 1, 2**53) for x in active),
        "active generations",
    )
    for op, w in dict_checked(doc["workflows"]).items():
        keys(w, "agent scope state cents proposed reserved expires approval")
        require(
            all(map(name, (op, w["agent"], w["scope"])))
            and w["state"]
            in ("paused", "approved", "cancelled", "dispatching", "unknown")
            and number(w["cents"], 1)
            and number(w["proposed"], 1)
            and number(w["reserved"])
            and number(w["expires"], 0, 2**53)
            and isinstance(w["approval"], str),
            "invalid workflow " + op,
        )


def binding(old: Doc, op: str, w: Doc) -> str:
    return digest(
        [
            old["generation"],
            w["agent"],
            old["agents"][w["agent"]],
            op,
            w["scope"],
            w["cents"],
            w["reserved"],
            w["expires"],
        ]
    )


def bounds(a: Doc, scope: str, automatic: bool) -> tuple[int, int]:
    if not a or not a["credential"] or scope not in a["scopes"] or not a["limit"]:
        return 0, 0
    cap = min(a["budget"], a["auto"]) if automatic else a["budget"]
    return min(a["limit"], cap), cap


def compare_agent(a: Doc, b: Doc) -> Doc:
    delta = {
        k: [a.get(k), b.get(k)]
        for k in sorted(a.keys() | b.keys())
        if a.get(k) != b.get(k)
    }
    labels: set[str] = set()
    witnesses = []
    if a and b:
        if set(CONTRACT) & delta.keys():
            labels.add("breaking")
        if {"semantics", "recovery"} & delta.keys():
            labels.add("unknown")
        if b["policy"] < a["policy"] or (
            set(POLICY) & delta.keys() and b["policy"] == a["policy"]
        ):
            labels.add("breaking")
        if (
            {"destination", "effect", "tool"} & delta.keys()
            and b["credential"]
            and b["scopes"]
            and b["limit"]
            and b["budget"]
        ):
            labels.add("security expansion")
    for scope in sorted(set(a.get("scopes", [])) | set(b.get("scopes", []))):
        for auto in (False, True):
            x, y = bounds(a, scope, auto), bounds(b, scope, auto)
            for left, right, label in (
                (x, y, "security expansion"),
                (y, x, "security restriction"),
            ):
                if right[0] > left[0] or right[1] > left[1]:
                    labels.add(label)
                    cents, reserved = (
                        (left[0] + 1, 0) if right[0] > left[0] else (1, left[1])
                    )
                    witnesses.append(
                        {
                            "change": label,
                            "scope": scope,
                            "automatic": auto,
                            "cents": cents,
                            "reserved": reserved,
                        }
                    )
    return {
        "changes": delta,
        "labels": sorted(labels or {"equivalent"}),
        "witnesses": witnesses,
    }


def plan(old: Doc, new: Doc, op: str, w: Doc, diff: Doc, hold: str, now: int) -> Doc:
    a = old["agents"].get(w["agent"])
    b = new["agents"].get(w["agent"])
    approved = w["state"] == "approved" or bool(w["approval"])
    valid = bool(
        a
        and a == b
        and old["generation"] == new["generation"]
        and w["state"] == "approved"
        and w["expires"] > now
        and w["proposed"] == w["cents"]
        and w["approval"] == binding(old, op, w)
        and not hold
    )

    def result(route: str, reason: str) -> Doc:
        return {
            "agent": w["agent"],
            "route": route,
            "reason": reason,
            "invalid_approval": approved and not valid,
        }

    if w["state"] in PENDING:
        return result(
            "reconcile",
            "resolve original operation with original merchant before any retry",
        )
    if hold or not a:
        return result("suspend", hold or "missing source agent")
    if w["state"] == "cancelled" or not b:
        return result(
            "terminate", "retire unclaimed work only, preserve its audit record"
        )
    if "unknown" in diff["labels"]:
        return result("suspend", "review adapter semantics and recovery promises")
    if "breaking" in diff["labels"]:
        return result("migrate", "map state and contract explicitly, then recheck")
    if set(b["input"]) != {"cents"}:
        return result("suspend", "inventory cannot bind additional parameters")
    cents = w["proposed"]
    limit, cap = bounds(b, w["scope"], False)
    if cents > limit or cents + w["reserved"] > cap:
        return result(
            "suspend", "credential, scope or remaining spending authority insufficient"
        )
    if (
        cents != w["cents"]
        or (approved and not valid)
        or (cents + w["reserved"] > b["auto"] and not valid)
    ):
        return result(
            "renew", "obtain fresh consent for current release, terms and expiry"
        )
    if a != b or old["generation"] != new["generation"]:
        return result("reauthorize", "obtain a fresh live decision before continuing")
    return result("resume", "unchanged snapshot, enforce live checks on dispatch")


def assess(
    old: Doc,
    new: Doc,
    snapshot: Doc | None = None,
    at: int | None = None,
    block_expansion: bool = True,
) -> Doc:
    release(old)
    release(new)
    now = int(time.time()) if at is None else at
    require(
        number(now, 0, 2**53) and type(block_expansion) is bool, "invalid gate settings"
    )
    source, target = digest(old), digest(new)
    hold = ""
    if new["generation"] <= old["generation"] and target != source:
        hold = "rollback or generation collision, fence writers and issue a forward generation"
    if snapshot is not None:
        inventory(snapshot)
        if snapshot["source"] != source or snapshot["active"] != [old["generation"]]:
            hold = "source mismatch or mixed generations, freeze and refresh inventory"
    changes = {
        agent: compare_agent(old["agents"].get(agent, {}), new["agents"].get(agent, {}))
        for agent in sorted(old["agents"].keys() | new["agents"].keys())
    }
    workflows = {
        op: plan(old, new, op, w, changes.get(w["agent"], {}), hold, now)
        for op, w in (snapshot or {}).get("workflows", {}).items()
    }
    labels = {label for d in changes.values() for label in d["labels"]} - {"equivalent"}
    if hold:
        labels.add("breaking")
    routes = {row["route"] for row in workflows.values()}
    if "reconcile" in routes:
        labels.add("requires reconciliation")
    if "renew" in routes:
        labels.add("requires renewed approval")
    blockers = sorted(
        labels
        & (
            {"breaking", "unknown"}
            | ({"security expansion"} if block_expansion else set())
        )
    )
    blockers += sorted(routes - SAFE)
    return {
        "format": "report/1",
        "source": source,
        "target": target,
        "snapshot": digest(snapshot) if snapshot else None,
        "evaluated_at": now,
        "block_expansion": block_expansion,
        "labels": sorted(labels or {"equivalent"}),
        "hold": hold,
        "agents": changes,
        "workflows": workflows,
        "blockers": blockers,
        "gate": "block" if blockers else "pass",
    }


def guard(report: Doc, operation: str) -> None:
    """Check a trusted, freshly generated plan before handing control to the orchestrator."""
    if report["gate"] != "pass" or report["workflows"][operation]["route"] != "resume":
        raise PermissionError("automatic resume refused, inspect migration plan")


def main() -> int:
    parser = argparse.ArgumentParser(prog="langcordon")
    parser.add_argument(
        "command", choices=["scan", "test", "diff", "migration-plan", "verify-release"]
    )
    parser.add_argument("files", nargs="*")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--at", type=int)
    parser.add_argument("--config")
    args = parser.parse_args()
    try:
        report: Doc
        if args.command == "scan":
            require(len(args.files) == 1, "scan RELEASE")
            doc = read(args.files[0])
            release(doc)
            report = {
                "valid": True,
                "digest": digest(doc),
                "agents": len(doc["agents"]),
            }
        elif args.command == "test":
            from cordon_cases import selftest

            report = selftest()
        else:
            n = 2 if args.command == "diff" else 3
            require(
                len(args.files) == n,
                "expected OLD NEW" + (" INVENTORY" if n == 3 else ""),
            )
            config = read(args.config) if args.config else {"block_expansion": True}
            keys(config, "block_expansion")
            docs = [read(p) for p in args.files]
            report = assess(
                docs[0],
                docs[1],
                docs[2] if n == 3 else None,
                args.at,
                config["block_expansion"],
            )
        if args.json or "gate" not in report:
            print(json.dumps(report, sort_keys=True, indent=None if args.json else 2))
        else:
            print(report["gate"].upper(), ", ".join(report["labels"]), report["hold"])
            for agent, row in report["agents"].items():
                if row["changes"]:
                    print(
                        agent, row["labels"], json.dumps(row["changes"], sort_keys=True)
                    )
                    for witness in row["witnesses"]:
                        print("  witness", witness)
            for op, row in report["workflows"].items():
                print(op, row["agent"], row["route"], row["reason"])
        return int(args.command == "verify-release" and report.get("gate") != "pass")
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RecursionError,
        AssertionError,
    ) as error:
        print(json.dumps({"gate": "block", "labels": ["unknown"], "error": str(error)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())

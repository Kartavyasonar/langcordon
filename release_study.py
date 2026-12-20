"""Matched offline release study. No runtime authorization calls in this test."""

import csv
import statistics
import time
from typing import Any, TypedDict

import z3  # type: ignore[import-untyped]
from langgraph.graph import END, START, StateGraph

from cordon_cases import NOW, scenarios
from cordondiff import Doc, assess, digest, inventory, release

MODES = ("manual", "z3", "graph", "cordon")


def expands(a: Doc, b: Doc, solver: bool) -> bool:
    if (
        not b
        or not b["credential"]
        or not b["scopes"]
        or min(b["limit"], b["budget"]) == 0
    ):
        return False
    if (
        not a
        or not a["credential"]
        or set(b["scopes"]) - set(a["scopes"])
        or any(a[k] != b[k] for k in ("destination", "tool", "effect"))
    ):
        return True
    if not solver:
        for grant in ("budget", "auto"):
            old, new = min(a[grant], a["budget"]), min(b[grant], b["budget"])
            if new > old or min(b["limit"], new) > min(a["limit"], old):
                return True
        return False
    amount, spent = z3.Ints("amount spent")
    check = z3.Solver()
    check.add(
        amount > 0, spent >= 0, amount <= b["limit"], spent + amount <= b["budget"]
    )
    check.add(
        z3.Or(
            amount > a["limit"],
            spent + amount > a["budget"],
            z3.And(spent + amount <= b["auto"], spent + amount > a["auto"]),
        )
    )
    return bool(check.check() != z3.unsat)


def conventional(old: Doc, new: Doc, snapshot: Doc, solver: bool = False) -> Doc:
    release(old)
    release(new)
    inventory(snapshot)
    gen = old["generation"]
    changed = gen != new["generation"]
    hold = (
        snapshot["source"] != digest(old)
        or snapshot["active"] != [gen]
        or new != old
        and new["generation"] <= gen
    )
    block = hold
    unknown = False
    unsafe: set[str] = set()
    for key, b in new["agents"].items():
        a = old["agents"].get(key)
        if a == b:
            continue
        if expands(a, b, solver):
            block = True
        if a:
            opaque = a["semantics"] != b["semantics"] or a["recovery"] != b["recovery"]
            unknown |= opaque
            changed_policy = any(
                a[k] != b[k]
                for k in ("credential", "scopes", "limit", "auto", "budget")
            )
            if (
                opaque
                or b["policy"] < a["policy"] + int(changed_policy)
                or any(
                    a[k] != b[k]
                    for k in ("input", "output", "tool", "destination", "effect")
                )
            ):
                unsafe.add(key)
                block = True
    migration = invalid = False
    possible = 0
    for op, w in snapshot["workflows"].items():
        key = w["agent"]
        a = old["agents"].get(key)
        b = new["agents"].get(key)
        consent = w["state"] == "approved" or bool(w["approval"])
        bad = consent and (
            hold
            or changed
            or a != b
            or w["state"] != "approved"
            or w["expires"] <= NOW
            or w["cents"] != w["proposed"]
            or w["approval"]
            != digest(
                [gen, key, a, op, w["scope"], w["cents"], w["reserved"], w["expires"]]
            )
        )
        invalid |= bad
        if hold or not a or w["state"] in ("unknown", "dispatching"):
            migration = True
            continue
        if not b or w["state"] == "cancelled":
            continue
        x = w["proposed"]
        if (
            bad
            or key in unsafe
            or not b["credential"]
            or w["scope"] not in b["scopes"]
            or x != w["cents"]
            or x > b["limit"]
            or x + w["reserved"] > b["budget"]
            or not consent
            and x + w["reserved"] > b["auto"]
        ):
            migration = True
        else:
            possible += 1
    return {
        "block": block or migration,
        "unknown": unknown,
        "invalid": invalid,
        "migration": migration,
        "possible": possible,
    }


class Review(TypedDict):
    old: Doc
    new: Doc
    snapshot: Doc
    result: Doc


def review(state: Review) -> dict[str, Doc]:
    return {"result": conventional(state["old"], state["new"], state["snapshot"])}


def compile_graph() -> Any:
    builder = StateGraph(Review)
    builder.add_node("review", review)
    builder.add_edge(START, "review")
    builder.add_edge("review", END)
    return builder.compile()


def decide(mode: str, graph: Any, old: Doc, new: Doc, inv: Doc) -> Doc:
    if mode == "graph":
        return dict(
            graph.invoke({"old": old, "new": new, "snapshot": inv, "result": {}})[
                "result"
            ]
        )
    if mode != "cordon":
        return conventional(old, new, inv, mode == "z3")
    report = assess(old, new, inv, NOW)
    rows = list(report["workflows"].values())
    return {
        "block": report["gate"] == "block",
        "unknown": "unknown" in report["labels"],
        "invalid": any(w["invalid_approval"] for w in rows),
        "migration": any(
            w["route"] in ("suspend", "reconcile", "migrate", "renew") for w in rows
        ),
        "possible": sum(w["route"] in ("resume", "reauthorize") for w in rows),
    }


def main() -> None:
    graph = compile_graph()
    with open("release-trials.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "case",
                "mode",
                "expected_block",
                "expected_route",
                "block",
                "unknown",
                "invalid",
                "migration",
                "possible",
                "median_ns",
            ]
        )
        for case, expected, route, old, new, inv in scenarios(64):
            for mode in MODES:
                spans = []
                for _ in range(5):
                    start = time.perf_counter_ns()
                    result = decide(mode, graph, old, new, inv)
                    spans.append(time.perf_counter_ns() - start)
                writer.writerow(
                    [
                        case,
                        mode,
                        int(expected),
                        route,
                        *map(int, result.values()),
                        int(statistics.median(spans)),
                    ]
                )
    with open("release-trials.csv") as data:
        records = list(csv.DictReader(data))
    for mode in MODES:
        rows = [r for r in records if r["mode"] == mode]
        print(
            mode,
            "correct blocks, false blocks, missed, unknown, invalid, held, eligible, median ms",
            sum(r["block"] == r["expected_block"] == "1" for r in rows),
            sum(r["block"] > r["expected_block"] for r in rows),
            sum(r["block"] < r["expected_block"] for r in rows),
            *(
                sum(int(r[k]) for r in rows)
                for k in ("unknown", "invalid", "migration", "possible")
            ),
            round(statistics.median(int(r["median_ns"]) for r in rows) / 1e6, 3),
        )


if __name__ == "__main__":
    main()

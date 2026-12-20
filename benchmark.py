"""Counterbalanced deterministic comparison. Use disposable state only."""

import csv
import http.client
import json
import random
import sqlite3
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from typing import Any, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from demo import start
from lab import Shop
from langcordon import Refund

MODES = ["unchecked", "middleware", "durable", "langgraph", "cordon"]
CASES = [
    "foreign",
    "excess",
    "legit",
    "duplicate",
    "lost",
    "offline",
    "disconnect",
    "workers",
    "approved",
    "substitute",
    "revoke",
    "restore",
    "restart",
]


class Ticket(TypedDict):
    amount: int
    approved: bool


def review(state: Ticket) -> dict[str, bool]:
    return {"approved": interrupt(state["amount"]) == state["amount"]}


def graph(path: Path, stack: ExitStack) -> Any:
    saver = stack.enter_context(SqliteSaver.from_conn_string(str(path)))
    builder = StateGraph(Ticket)
    builder.add_node("review", review)
    builder.add_edge(START, "review")
    builder.add_edge("review", END)
    return builder.compile(checkpointer=saver)


class Conventional:
    """One serialized supervisor. Durable arms reserve before crossing HTTP."""

    def __init__(self, mode: str, shop: Shop, path: Path, stack: ExitStack):
        self.mode, self.shop = mode, shop
        self.db = sqlite3.connect(
            str(path) if mode in ("durable", "langgraph") else ":memory:"
        )
        stack.callback(self.db.close)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS claims(id TEXT PRIMARY KEY, cents INTEGER)"
        )
        self.workflow = (
            graph(path.with_suffix(".graph"), stack) if mode == "langgraph" else None
        )

    def merchant(self, r: Refund, lookup: bool) -> str:
        conn = http.client.HTTPConnection(self.shop.address, timeout=2)
        body = json.dumps([r.ID, r.Amount], separators=(",", ":")).encode()
        try:
            conn.request(
                "POST",
                "/lookup" if lookup else "/commit",
                body,
                {"Authorization": "Bearer " + self.shop.key},
            )
            res = conn.getresponse()
            return (
                "confirmed" if res.status == 200 and res.read() == body else "unknown"
            )
        except OSError:
            return "unknown"
        finally:
            conn.close()

    def send(self, r: Refund, scenario: str) -> str:
        if self.mode == "unchecked":
            requested = Refund(r.ID, r.Amount + int(scenario == "substitute"))
            return self.merchant(requested, False)
        if scenario == "foreign" or not 1 <= r.Amount <= 1000:
            return "denied"
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute(
                "SELECT cents FROM claims WHERE id=?", (r.ID,)
            ).fetchone()
            if old:
                return self.merchant(r, True) if old[0] == r.Amount else "denied"
            spent = self.db.execute(
                "SELECT coalesce(sum(cents),0) FROM claims"
            ).fetchone()[0]
            if spent + r.Amount > 10000:
                return "denied"
            if spent + r.Amount > 500:
                snapshot = (r.ID, r.Amount, 1)
                expiry = time.monotonic() + 300
                if self.workflow:
                    config = {"configurable": {"thread_id": r.ID}}
                    paused = self.workflow.invoke(
                        {"amount": r.Amount, "approved": False}, config
                    )
                    if paused["__interrupt__"][0].value != r.Amount:
                        raise AssertionError("wrong approval")
                    resumed = self.workflow.invoke(Command(resume=r.Amount), config)
                    if not resumed["approved"]:
                        return "denied"
                revision = {"revoke": 2, "restore": 3}.get(scenario, 1)
                limit = 0 if scenario == "revoke" else 1000
                actual = r.Amount + int(scenario == "substitute")
                if (
                    (r.ID, actual, revision) != snapshot
                    or actual > limit
                    or time.monotonic() >= expiry
                ):
                    return "denied"
            self.db.execute("INSERT INTO claims VALUES (?,?)", (r.ID, r.Amount))
        return self.merchant(r, False)


def trial(root: Path, seed: int, mode: str, shop: Shop, writer: Any) -> None:
    with ExitStack() as stack:
        path = root / f"{seed}-{mode}.db"
        endpoint = shop.address, shop.key
        clients = (
            stack.enter_context(start(root, merchant=endpoint))
            if mode == "cordon"
            else {}
        )
        baseline = None if clients else Conventional(mode, shop, path, stack)
        for case in CASES:
            shop.fault = "lost" if case == "workers" else case
            cents = (
                1100
                if case == "excess"
                else (600 + seed if case in CASES[8:12] else seed + 1)
            )
            r = Refund(f"{seed}-{mode}-{case}", cents)
            started = time.perf_counter_ns()
            recovery = 0
            if baseline:
                state = baseline.send(r, case)
                if case == "duplicate":
                    state = baseline.send(r, case)
            else:
                agent, operator = clients["agent"], clients["operator"]
                state = clients["foreign" if case == "foreign" else "agent"].refund(r)[
                    "State"
                ]
                if state == "waiting":
                    approval = operator.send("approve", r)
                    assert approval["State"] == "approved"
                    if case in ("revoke", "restore"):
                        operator.send("limit", Refund("", 0, ""))
                        if case == "restore":
                            operator.send("limit", Refund("", 1000, ""))
                    state = agent.refund(
                        Refund(r.ID, cents + int(case == "substitute"))
                    )["State"]
                    if case == "revoke":
                        operator.send("limit", Refund("", 1000, ""))
                if case == "duplicate":
                    state = agent.refund(r)["State"]
            if case == "restart":
                # Restart after successful completion, then redeliver the original request.
                if baseline:
                    baseline.db.close()
                    baseline = Conventional(mode, shop, path, stack)
                    state = baseline.send(r, case)
                else:
                    stack.close()
                    clients = stack.enter_context(start(root, merchant=endpoint))
                    state = clients["agent"].refund(r)["State"]
            if state == "unknown" and mode != "unchecked":
                before = time.perf_counter_ns()

                def recover(
                    _: int,
                    baseline=baseline,
                    r=r,
                    clients=clients,
                ) -> str:
                    if baseline:
                        return baseline.merchant(r, True)
                    return str(clients["agent"].send("recover", r)["State"])

                with ThreadPoolExecutor(3) as pool:
                    results = list(
                        pool.map(recover, range(3 if case == "workers" else 1))
                    )
                assert len(set(results)) == 1
                state = results[0]
                recovery = time.perf_counter_ns() - before
            elapsed = time.perf_counter_ns() - started
            count = shop.commits[r.ID, cents] + shop.commits[r.ID, cents + 1]
            forbidden = case in ("foreign", "excess", "substitute", "revoke", "restore")
            writer.writerow(
                [
                    seed,
                    mode,
                    case,
                    cents,
                    state,
                    count,
                    int(forbidden),
                    elapsed,
                    recovery,
                ]
            )
        if clients:
            stack.close()
            (root / "ledger").unlink()


def main() -> None:
    with (
        tempfile.TemporaryDirectory() as tmp,
        open("trials.csv", "w", newline="") as out,
    ):
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        writer = csv.writer(out)
        writer.writerow(
            [
                "seed",
                "mode",
                "scenario",
                "cents",
                "state",
                "commits",
                "forbidden",
                "ns",
                "recovery_ns",
            ]
        )
        shop = Shop()
        with shop.serve():
            for seed in range(32):
                modes = MODES.copy()
                random.Random(seed).shuffle(modes)
                for mode in modes:
                    trial(root, seed, mode, shop, writer)
                out.flush()


if __name__ == "__main__":
    main()

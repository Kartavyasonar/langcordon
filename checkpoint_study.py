"""Reopen real LangGraph checkpoints after offline screening. No merchant is invoked."""

import csv
import tempfile
from contextlib import ExitStack
from pathlib import Path

from langgraph.types import Command

from benchmark import graph
from cordon_adapter import resume_graph
from cordon_cases import fixture
from release_study import MODES, compile_graph, decide


def main() -> None:
    screening = compile_graph()
    with open("checkpoint-trials.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["mode", "operation", "paused", "resumed"])
        for mode in MODES:
            old, new, inv = fixture("unchanged", 16)
            with tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / "review.db"
                with ExitStack() as first:
                    g = graph(db, first)
                    for op, row in inv["workflows"].items():
                        g.invoke(
                            {"amount": row["cents"], "approved": False},
                            {"configurable": {"thread_id": op}},
                        )
                with ExitStack() as second:
                    app = graph(db, second)
                    decision = decide(mode, screening, old, new, inv)
                    for op, row in inv["workflows"].items():
                        cfg = {"configurable": {"thread_id": op}}
                        before = app.get_state(cfg)
                        paused = (
                            before.next == ("review",)
                            and before.values["amount"] == row["cents"]
                        )
                        if not paused or decision["block"]:
                            raise RuntimeError("expected approved unchanged release")
                        if mode == "cordon":
                            result = resume_graph(
                                app, old, new, inv, op, row["agent"], row["scope"]
                            )
                        else:
                            result = app.invoke(Command(resume=row["cents"]), cfg)
                        ok = result["approved"] and not app.get_state(cfg).next
                        writer.writerow([mode, op, int(paused), int(ok)])
                        if not ok:
                            raise RuntimeError("resume failed")
            print(mode, "16/16 resumed")


if __name__ == "__main__":
    main()

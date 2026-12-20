"""Persist the graph interrupt, reopen it, then let Go reauthorize the refund."""

import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path

from langgraph.types import Command

from benchmark import graph
from demo import start
from langcordon import Refund


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        with start(root) as roles:
            agent, operator = roles["agent"], roles["operator"]
            for revoke in (False, True):
                r = Refund("revoked" if revoke else "allowed", 650)
                cfg = {"configurable": {"thread_id": r.ID}}
                receipt = agent.refund(r)
                assert receipt["State"] == "waiting"
                with ExitStack() as first:
                    pause = graph(root / "workflow.db", first).invoke(
                        {"amount": r.Amount, "approved": False}, cfg
                    )
                    assert pause["__interrupt__"][0].value == r.Amount
                approval = operator.send("approve", r)
                assert approval["State"] == "approved"
                if revoke:
                    operator.send("limit", Refund("", 0, ""))
                with ExitStack() as second:
                    resumed = graph(root / "workflow.db", second).invoke(
                        Command(resume=r.Amount), cfg
                    )
                    if resumed["approved"]:
                        outcome = agent.refund(r)["State"]
                        print(r.ID, outcome)
                        assert outcome == ("rejected" if revoke else "confirmed")
                    else:
                        raise AssertionError("approval missing")


if __name__ == "__main__":
    main()

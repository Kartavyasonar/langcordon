"""Trusted single-writer demo. The workflow already exists when verification runs."""

import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path

from benchmark import graph
from cordon_adapter import resume_graph, resume_sdk
from cordondiff import read
from demo import start


def main() -> None:
    old, candidate, snapshot = map(
        read, ("release.json", "expansion.json", "inventory.json")
    )
    identity = ("op-0", "team-0", "east")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        cfg = {"configurable": {"thread_id": identity[0]}}
        with ExitStack() as first:
            graph(root / "state", first).invoke({"amount": 250, "approved": False}, cfg)
        with ExitStack() as second, start(root) as clients:
            app = graph(root / "state", second)
            try:
                resume_graph(app, old, candidate, snapshot, *identity)
            except PermissionError:
                print("expansion blocked, checkpoint retained", app.get_state(cfg).next)
            else:
                raise RuntimeError("unsafe resume")
            result = resume_graph(app, old, old, snapshot, *identity)
            if result["approved"]:
                receipt = resume_sdk(clients["agent"], old, old, snapshot, *identity)
                print("original release", receipt["State"])
                if receipt["State"] == "confirmed":
                    return
            raise RuntimeError("resume failed")


if __name__ == "__main__":
    main()

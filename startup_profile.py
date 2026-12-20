"""Measure process creation through first bound listener, excluding compilation."""

import subprocess
import tempfile
from pathlib import Path
from time import perf_counter_ns

from demo import start


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        print("iteration,ready_ns")
        for i in range(20):
            t = perf_counter_ns()
            with start(root):
                print(i, perf_counter_ns() - t, sep=",")


if __name__ == "__main__":
    main()

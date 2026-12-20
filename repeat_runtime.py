"""Run the original benchmark with a private working directory, preserving trials.csv."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    version = subprocess.check_output(["go", "version"], text=True)
    if "go1.27.5 " not in version:
        raise RuntimeError("this reproduction requires Go 1.27.5")
    dest = root / "rerun-go1275.csv"
    with tempfile.TemporaryDirectory() as tmp:
        for pattern in ("*.go", "*.py", "go.mod", "go.sum", "limit.json"):
            for file in root.glob(pattern):
                shutil.copyfile(file, Path(tmp) / file.name)
        for script in ("benchmark.py", "compare_runs.py"):
            subprocess.run(
                [sys.executable, script], cwd=tmp, check=True, env=dict(os.environ)
            )
        shutil.copyfile(Path(tmp) / "trials.csv", dest)

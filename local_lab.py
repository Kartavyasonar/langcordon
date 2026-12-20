"""Convenience launcher for the installed lab."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
interpreter = Path(sys.executable)
for script in ("compare_runs.py", "crash_compare.py"):
    subprocess.run([str(interpreter), "-B", script], cwd=root, env=env, check=True)

"""Run from the source directory. The supervisor owns the local service."""

import subprocess
import tempfile
from pathlib import Path

from demo import start
from langcordon import Refund

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
    with start(root) as roles:
        print(roles["agent"].refund(Refund("order-1-return", 125))["State"])

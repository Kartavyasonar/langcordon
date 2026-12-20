"""Run only on a disposable, private local cluster, created here."""

import os
import secrets
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def check() -> None:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        data = root / "cluster"
        password = secrets.token_hex(24)
        pw = root / "password"
        pw.write_text(password)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        subprocess.run(
            [
                "initdb",
                "-D",
                str(data),
                "-U",
                "postgres",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(pw),
                "--locale=C",
                "-E",
                "UTF8",
            ],
            check=True,
        )
        pw.unlink()
        env = dict(
            os.environ,
            TEST_PG=f"postgres://postgres:{password}@127.0.0.1:{port}/postgres?sslmode=disable",
        )
        ctl = ["pg_ctl", "-D", str(data), "-w"]
        for stage in ("before", "after"):
            subprocess.run(
                [
                    *ctl,
                    "start",
                    "-l",
                    str(root / "log"),
                    "-o",
                    f"-h 127.0.0.1 -p {port}",
                ],
                check=True,
            )
            stopped = False
            try:
                subprocess.run(
                    ["go", "test", "-race", "-count=1", "-v", "./..."],
                    env=dict(env, PG_STAGE=stage),
                    check=True,
                )
                if stage == "before":
                    marker = root / "active"
                    with subprocess.Popen(
                        [
                            "go",
                            "test",
                            "-race",
                            "-count=1",
                            "-v",
                            "-run",
                            "^TestInterruptedWrite$",
                        ],
                        env=dict(env, PG_READY=str(marker)),
                    ) as child:
                        end = time.monotonic() + 60
                        while not marker.exists():
                            if child.poll() is not None or time.monotonic() > end:
                                raise RuntimeError("writer did not start")
                            time.sleep(0.1)
                        subprocess.run([*ctl, "stop", "-m", "immediate"], check=True)
                        stopped = True
                        if child.wait(timeout=60):
                            raise RuntimeError("interrupted write failed")
            finally:
                if not stopped:
                    subprocess.run([*ctl, "stop", "-m", "fast"], check=True)


if __name__ == "__main__":
    check()

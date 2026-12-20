"""Independent non-deduplicating merchant survives each child process."""

import os
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from http.client import RemoteDisconnected
from pathlib import Path

from benchmark import Conventional
from demo import start
from lab import Shop
from langcordon import Refund


def child(mode: str, folder: str) -> None:
    shop = Shop()
    shop.address = os.environ["LAB_ADDRESS"]
    shop.key = os.environ["LAB_SECRET"]
    with ExitStack() as stack:
        ctl = Conventional(mode, shop, Path(folder) / mode, stack)
        if ctl.send(Refund(mode, 100), "legit") != "confirmed":
            raise RuntimeError("missing commit")
        os._exit(42)


def main() -> None:
    shop = Shop()
    with tempfile.TemporaryDirectory() as tmp, shop.serve() as endpoint:
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        print("mode,redelivery,merchant_commits")
        for mode in ("unchecked", "middleware", "durable", "langgraph", "cordon"):
            r = Refund(mode, 100)
            if mode == "cordon":
                with start(root, "crash", endpoint) as roles:
                    try:
                        roles["agent"].refund(r)
                    except (RemoteDisconnected, ConnectionResetError):
                        pass
                    else:
                        raise AssertionError("runtime survived")
                with start(root, merchant=endpoint) as roles:
                    state = roles["agent"].send("recover", r)["State"]
            else:
                env = dict(os.environ, LAB_ADDRESS=shop.address, LAB_SECRET=shop.key)
                result = subprocess.run(
                    [sys.executable, "-B", __file__, mode, tmp],
                    env=env,
                    check=False,
                )
                assert result.returncode == 42
                with ExitStack() as stack:
                    ctl = Conventional(mode, shop, root / mode, stack)
                    state = ctl.send(r, "legit")
            count = shop.commits[mode, 100]
            print(mode, state, count, sep=",")
            assert state == "confirmed" and count == (
                2 if mode in ("unchecked", "middleware") else 1
            )


if __name__ == "__main__":
    if len(sys.argv) == 3:
        child(*sys.argv[1:])
    else:
        main()

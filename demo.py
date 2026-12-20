import os
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from http.client import RemoteDisconnected
from pathlib import Path

from diff import compare
from langcordon import Client, Refund


@contextmanager
def start(
    root: Path, fault: str = "", merchant: tuple[str, str] | None = None
) -> Iterator[dict[str, Client]]:
    env = os.environ.copy()
    env.pop("CORDON_POSTGRES", None)
    env.pop("CORDON_MERCHANT", None)
    env.pop("CORDON_MERCHANT_KEY", None)
    if merchant:
        env.update(CORDON_MERCHANT=merchant[0], CORDON_MERCHANT_KEY=merchant[1])
    keys = {role: secrets.token_hex(32) for role in ("agent", "operator", "foreign")}
    env.update({"CORDON_" + role: key for role, key in keys.items()})
    env.update(CORDON_DB=str(root / "ledger"), CORDON_PORT="0", CORDON_FAULT=fault)
    with subprocess.Popen(
        [str(root / "server.exe")], env=env, stdout=subprocess.PIPE, text=True
    ) as proc:
        try:
            assert proc.stdout
            address = proc.stdout.readline().strip()
            yield {role: Client(address, key) for role, key in keys.items()}
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=5)


def check(client: Client, action: str, proposal: Refund, expected: str) -> None:
    state = client.send(action, proposal)["State"]
    print(action, proposal.ID, proposal.Amount, state)
    if state != expected:
        raise AssertionError(expected)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        with start(root) as clients:
            a, op = clients["agent"], clients["operator"]
            check(a, "refund", Refund("ok", 100), "confirmed")
            check(a, "refund", Refund("large", 1001), "rejected")
            check(clients["foreign"], "refund", Refund("ok", 100), "denied")
            r = Refund("paused", 700)
            check(a, "refund", r, "waiting")
            check(op, "approve", r, "approved")
            check(a, "refund", Refund("paused", 701), "denied")
            check(op, "limit", Refund("", 0, ""), "updated")
            check(a, "refund", r, "rejected")
            check(op, "limit", Refund("", 1000, ""), "updated")
        for fault in ("lost", "opaque", "crash"):
            proposal = Refund(fault, 100)
            with start(root, fault) as clients:
                if fault == "crash":
                    try:
                        clients["agent"].refund(proposal)
                    except (RemoteDisconnected, ConnectionResetError):
                        print("merchant committed, runtime exited")
                    else:
                        raise AssertionError("expected crash")
                else:
                    check(clients["agent"], "refund", proposal, "unknown")
            with start(root) as clients:
                check(
                    clients["agent"],
                    "recover",
                    proposal,
                    "unknown" if fault == "opaque" else "confirmed",
                )
        print(compare(1000, 1500))
        if (
            subprocess.run(
                [sys.executable, "diff.py", "limit.json", "expanded.json"],
                check=False,
            ).returncode
            != 1
        ):
            raise AssertionError("release gate failed")


if __name__ == "__main__":
    main()

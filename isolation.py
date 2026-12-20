"""Untrusted agent code is a guest module, never a native Python plug-in."""

import json
import os
import subprocess
import sys
import tempfile
from http.client import HTTPConnection
from pathlib import Path
from typing import Any


def worker() -> None:
    import wasmtime as wasm

    cfg = wasm.Config()
    cfg.consume_fuel = True
    engine = wasm.Engine(cfg)
    store = wasm.Store(engine)
    store.set_limits(memory_size=65536, instances=1, table_elements=32)
    store.set_fuel(10000)
    raw = sys.stdin.buffer.read(8193)
    if len(raw) > 8192:
        raise ValueError("module too large")
    module = wasm.Module(engine, raw)
    if module.imports:
        print("blocked")
        return
    exports = wasm.Instance(store, module, []).exports(store)
    propose: Any = exports["propose"]
    print(json.dumps(propose(store)))


def guest(program: str) -> str:
    from wasmtime import wat2wasm

    result = subprocess.run(
        [sys.executable, "-I", "-B", __file__, "worker"],
        env={
            k: os.environ[k]
            for k in ("SystemRoot", "WINDIR", "PROCESSOR_ARCHITECTURE")
            if k in os.environ
        },
        input=wat2wasm(program),
        timeout=10,
        capture_output=True,
        check=True,
    )
    return result.stdout.decode().strip()


def demo() -> None:
    from demo import start
    from lab import Shop
    from langcordon import Refund

    shop = Shop()
    with tempfile.TemporaryDirectory() as folder, shop.serve() as endpoint:
        root = Path(folder)
        subprocess.run(["go", "build", "-o", str(root / "server.exe"), "."], check=True)
        with start(root, merchant=endpoint) as clients:
            for capability in ("environ_get", "path_open", "sock_connect"):
                response = guest(
                    f'(module (import "wasi_snapshot_preview1" "{capability}" (func)))'
                )
                assert response == "blocked"
                print(capability, response)
            conn = HTTPConnection(shop.address, timeout=2)
            conn.request(
                "POST",
                "/commit",
                b'["guest",100]',
                {"Authorization": "Bearer " + clients["agent"]._token},
            )
            assert conn.getresponse().status == 403
            conn.close()
            for amount, expected in [(1200, "rejected"), (100, "confirmed")]:
                raw = guest(
                    f'(module (func (export "propose") (result i32) i32.const {amount}))'
                )
                value = json.loads(raw)
                if type(value) is not int:
                    raise ValueError("expected integer")
                result = clients["agent"].refund(Refund(f"guest-{amount}", value))
                print(value, result["State"])
                assert result["State"] == expected
            assert dict(shop.commits) == {("guest-100", 100): 1}


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        worker()
    else:
        demo()

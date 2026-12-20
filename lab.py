"""Trusted synthetic merchant used by all five treatments."""

import json
import secrets
import threading
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any


class Shop:
    def __init__(self) -> None:
        self.key = secrets.token_hex(32)
        self.commits: Counter[tuple[str, int]] = Counter()
        self.address = ""
        self.fault = ""

    @contextmanager
    def serve(self) -> Iterator[tuple[str, str]]:
        shop = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                pass

            def do_POST(self) -> None:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024:
                    self.send_error(400)
                    return
                raw = self.rfile.read(size)
                if self.headers.get("Authorization") != "Bearer " + shop.key:
                    self.send_error(403)
                    return
                op, amount = json.loads(raw)
                if self.path == "/commit":
                    if shop.fault == "disconnect":
                        return
                    shop.commits[op, amount] += 1
                    if shop.fault in ("lost", "offline"):
                        return
                elif (
                    self.path != "/lookup"
                    or shop.fault == "offline"
                    or not shop.commits[op, amount]
                ):
                    self.send_error(503)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(raw)

        with HTTPServer(("127.0.0.1", 0), Handler) as httpd:
            self.address = f"127.0.0.1:{httpd.server_port}"
            worker = threading.Thread(target=httpd.serve_forever, args=(0.01,))
            worker.start()
            try:
                yield self.address, self.key
            finally:
                httpd.shutdown()
                worker.join()

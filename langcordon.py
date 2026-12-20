"""Loopback refund client. Keep operator credentials outside the agent process."""

import hashlib
import http.client
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Refund:
    ID: str
    Amount: int
    Order: str = "order-1"


class Client:
    def __init__(self, address: str, token: str):
        host, port = address.split(":")
        if host != "127.0.0.1":
            raise ValueError("local runtime required")
        self.port = int(port)
        self._token = token

    def send(self, action: str, refund: Refund) -> dict[str, Any]:
        payload = {
            "Action": action,
            "ID": refund.ID,
            "Order": refund.Order,
            "Amount": refund.Amount,
        }
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=6)
        try:
            conn.request(
                "POST",
                "/v1/refund",
                json.dumps(payload, separators=(",", ":")),
                {"Authorization": "Bearer " + self._token},
            )
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(response.status)
            return dict(json.loads(response.read()))
        finally:
            conn.close()

    def refund(self, proposal: Refund) -> dict[str, Any]:
        return self.send("refund", proposal)


def verify(record: dict[str, Any], anchor: str) -> bool:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest() == anchor

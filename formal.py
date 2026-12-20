"""Exhaustive finite abstraction for a single high-risk operation."""

from collections.abc import Iterator
from typing import NamedTuple


class State(NamedTuple):
    phase: str = "waiting"
    live: bool = True
    fresh: bool = True
    claims: int = 0
    sender: bool = False
    effects: int = 0
    stale_negative: bool = False
    lookup: bool = True
    ack_pending: bool = False


def steps(s: State) -> Iterator[tuple[str, State]]:
    yield "revoke", s._replace(live=False)
    yield "expire", s._replace(fresh=False)
    yield "crash", s._replace(sender=False, stale_negative=False, ack_pending=False)
    yield "substitute", s
    if s.phase in ("waiting", "approved"):
        if not s.live or not s.fresh:
            yield "reject", s._replace(phase="rejected")
        elif s.phase == "waiting":
            yield "approve", s._replace(phase="approved")
        else:
            for worker in ("a", "b"):
                yield (
                    worker,
                    s._replace(phase="dispatching", claims=s.claims + 1, sender=True),
                )
    if s.sender:
        yield (
            "commit",
            s._replace(effects=s.effects + 1, sender=False, ack_pending=True),
        )
        yield "drop", s._replace(sender=False, phase="unknown")
    if s.phase in ("dispatching", "unknown"):
        if s.effects and s.lookup:
            yield "positive", s._replace(phase="confirmed")
        else:
            yield "read absent", s._replace(stale_negative=True)
        if s.ack_pending:
            yield "ack", s._replace(phase="confirmed", ack_pending=False)
            yield "lost", s._replace(phase="unknown", ack_pending=False)
    if s.stale_negative:
        yield (
            "late result",
            s._replace(
                stale_negative=False,
                phase="unknown" if s.phase == "dispatching" else s.phase,
            ),
        )


def check() -> None:
    todo = [State(), State(lookup=False)]
    seen: set[State] = set()
    edges = 0
    while todo:
        s = todo.pop()
        if s in seen:
            continue
        seen.add(s)
        assert 0 <= s.effects <= s.claims <= 1
        assert s.phase != "confirmed" or s.effects == 1
        for label, n in steps(s):
            edges += 1
            if n.claims > s.claims:
                assert s.phase == "approved" and s.live and s.fresh
            if label == "substitute":
                assert n == s
            if s.phase in ("confirmed", "rejected"):
                assert n.phase == s.phase
            if s.phase == "unknown":
                assert n.claims == s.claims
            todo.append(n)
    assert any(s.effects and s.phase == "unknown" for s in seen)
    assert any(not s.live and s.effects for s in seen)
    print(len(seen), "states", edges, "edges")


if __name__ == "__main__":
    check()

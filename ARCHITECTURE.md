# ADR 001 - narrow authority
Python proposes over loopback HTTP v1. Go owns the only refund adapter, principal mapping, policy, approval and durable journal. A separate operator grants consent. No generic function registration or model credentials. The first release fragment uses integer cents and one immutable owned order.
# ADR 002 - failure domains
Serialize claims before merchant writes. Keep merchant state independent. A crash between writes yields uncertainty. Prefer unavailable execution to unsafe retries. Start single writer. Defer caches, orchestration and distributed workers until fencing is tested.

# ADR 003 - durable state
bbolt file lock and transactions support a local single process. PostgreSQL uses SELECT FOR UPDATE on one runtime row. A different transaction on a separate merchant row simulates an independent commit, though database loss affects both. No cross-domain atomicity. Keep stores private and never restore stale snapshots.

The authorization point is the final check under lock in a successfully committed dispatch transaction. Time is sampled at the check. Revocation serializes with this claim and cannot recall work already claimed. Waiting -> approved -> dispatching -> confirmed or unknown. Low values skip waiting. Rejection is terminal. Dispatching after restart means uncertain even if a crash preceded the send. Positive lookup can advance dispatching or unknown to confirmed. A stale negative result cannot replace confirmation. A repeated refund only reads the existing claim.

The merchant deduplicates by ID. No redispatch protocol is enabled. Lookup absence is inconclusive. Opaque adapters require manual investigation. Compensation would need a separately authorized counter-effect with its own uncertainty. It is not implemented.

# ADR 004 - evidence
Responses expose events, nanosecond timestamps, synthetic identity, policy and tool digests and approval binding. The ID correlates calls. verify compares sorted compact ASCII JSON against a caller-retained SHA-256 anchor. Retain the digest independently at capture. Modification or truncation of that receipt changes its hash. Missing receipts require an independent inventory. No signature, global completeness, key compromise protection or defense against replacement of both anchor and record. Denied malformed requests have no durable audit trail.

See [continuation ADRs 005-007](AUDIT.md) for current storage initialization, the optional loopback merchant, restricted guest and model limits. The original per-request approval threshold now applies to cumulative order reservations.

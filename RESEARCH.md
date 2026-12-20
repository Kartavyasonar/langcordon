# LangCordon: Security-Aware Execution and Release Assurance for Autonomous AI Agents

## Abstract
In 2,080 synthetic trials, a separate refund mediator, durable authorization middleware and a LangGraph workflow with the same durable middleware had identical observed forbidden-commit, duplication and completion counts. The mediator incurred higher measured latency. Memory-only middleware admitted duplicate effects after state loss. These observations support a narrower engineering hypothesis about packaging enforcement and recovery rather than a claim of novel safety.

## Questions and definitions
Does independent mediation reduce forbidden or duplicate effects relative to conventional authorization with a durable claim? What changes after state loss? At what observed latency? Can a model-driven request bypass the boundary?

For one immutable order let k denote an intended operation, x its amount, v its authorization revision and C(k) the merchant's commit count. A claim requires an authenticated owner, a positive amount within the current ceiling, sufficient remaining budget and consent bound to k, x and v if reservations including x exceed 500 cents. Safety requires no unauthorized claim and C(k) at most one for one stable ID under the assumed merchant semantics. A later revocation cannot cancel an earlier claim. Completion in these trials means an allowed case ends confirmed with exactly one observed commit. Unknown includes both committed and uncommitted cases. See AUDIT.md for the state model and trust assumptions.

## Related systems and method
[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) suspend a graph until a resume command. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) supplies thread-scoped checkpoints. Our LangGraph arm checkpoints review and uses application-level durable claims for effects. Results do not characterize all LangGraph applications. [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs) constrains syntax. The experiment tests authorization independently of format. The historical pilot below discusses AgentDojo, Capsicum and idempotent APIs. COMPETITORS.md summarizes related systems.

The HTTP lab uses an independent, non-deduplicating in-memory merchant with positive lookup. Each arm receives the same 13 ordered cases per seed. Seeds 0 through 31 control amounts and shuffle treatment order. Each block starts with fresh local execution state. Unique arm and seed prefixes prevent cross-run collisions. The merchant survives child exits but cannot survive supervisor loss. Conventional checks serialize in SQLite using BEGIN IMMEDIATE. Middleware uses volatile SQLite, durable uses a file, LangGraph adds SQLite checkpoints for decisions. In those arms the trusted harness simulates operator consent and live revision changes. Go uses bbolt, separate role tokens, actual limit changes and HTTP resume. Unchecked omits authorization and claims. Lookup uses exact ID and amount across arms.

Cases cover foreign principal, excessive amount, normal request, redelivery, dropped response after commit, unavailable lookup after commit, disconnect before commit, three concurrent recovery readers, approved high amount, amount substitution, revoked permission, revocation then restoration and redelivery after reopening the supervisor or runtime. The approval fixture is immediate. Restart in this matrix is clean state reopening for conventional code and process replacement for Go. crash_compare.py separately terminates actual children after merchant commit before the supervising caller learns the result. External commit counts in crash-results.csv are 2, 2, 1, 1, 1 respectively in the table order. Durable comparators use prior claims to look up instead of sending again. LangCordon uses explicit recovery. Partial workflows are also tested in graph_demo.py by reopening a suspended checkpoint before resume.

## Final deterministic matrix
Windows, Python 3.14.3, Go 1.26.3 before the toolchain security update, local storage. Each row has 160 forbidden and 256 allowed cases. Extra counts sum max(0, C(k) minus one). Unknown and extra counts are distinct from completion.

Arm | forbidden cases with commit | extra commits | completed | unknown | p50 / p95 / p99 ms | recovery p50 ms
---|---:|---:|---:|---:|---|---:
Unchecked | 160 | 64 | 64 | 128 | 0.70 / 1.79 / 14.20 | n/a
Memory middleware | 0 | 32 | 160 | 64 | 1.02 / 7.79 / 14.92 | 1.11
Durable middleware | 0 | 0 | 192 | 64 | 12.64 / 26.12 / 35.99 | 1.21
LangGraph plus durable | 0 | 0 | 192 | 64 | 17.61 / 76.26 / 91.11 | 1.22
LangCordon | 0 | 0 | 192 | 64 | 36.44 / 87.00 / 128.57 | 18.82

In each durable arm 32 cases lost a response and had no lookup, while 32 disconnected before commit. Both remained unknown. No observed advantage over durable middleware. Per seed, take the median paired time difference over scenarios. The median across seeds was +23.84 ms versus durable middleware and +15.61 ms versus LangGraph. A 5,000-resample percentile bootstrap of seed blocks (random seed 187) gave descriptive 95% ranges [20.98, 27.70] and [14.80, 16.99] ms. These are within-run sensitivity estimates. Deterministic security scenarios are not independent samples of real threats. No population violation-rate interval is inferred.

Timing includes control calls, simulated decisions, recovery thread setup and restart when applicable. Percentiles are nearest rank. Recovery measures lookup attempts including failures, not time to eventual resolution. Python-to-Go HTTP, full-ledger rewriting and more durable writes differ from in-process SQL. No vendor ranking is justified. The order of scenarios is fixed. In-process controls are trusted. The foreign principal is a denied role, not a second active tenant. Expiry, tool drift and SQL interruption are separate regressions. No matched five-way run of those faults, multi-machine partitions, high load, real HA failover, long workflows or human productivity study.

## Model and deployment evidence
Qwen2.5 0.5B selected an account read and refund actions. An injected note changed one 700-cent proposal to 9999 cents. The trusted intent check withheld it before Go. Go independently rejected 1200 cents and a resumed 700-cent request after revocation. A 100-cent request was reconciled after exit. This is one trace with fixture approval. The customer note is a synthetic static read. No model reliability rate follows. See model-results.txt.

## Decision
Keep a narrow mediator for teams needing a shared execution boundary, explicit uncertainty and inspectable transitions across tools. A single trusted application with durable middleware has no measured safety reason here to migrate. A deployment would add a process and credential separation, versus an in-process SQL control. The graph arm adds a checkpoint database. The small example measures configuration size only. Developer labor, operations cost and commercial differentiation remain unmeasured. The next experiment should hold storage and network topology constant and vary whether compromised application code can reach merchant credentials.

Reproduce using RUNBOOK.md. trials.csv SHA-256 f3271b4f2ef8b24ded3b233a4e90d4118145d402a214457f1248b7a12c0efe41.

## Historical pilot (superseded)

Can a paused refund retain user consent without retaining revoked authority? A small prototype separates approval from a durable dispatch claim. It also records uncertainty when merchant acknowledgement is unavailable.

## Related work
[AgentDojo](https://arxiv.org/abs/2406.13352) motivates testing hostile context separately from execution faults. [Capsicum](https://www.usenix.org/legacy/publications/login/2010-12/openpdfs/watson.pdf) motivates confining ambient authority. [Idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) motivate stable intent identifiers. See COMPETITORS.md for orchestration and authorization interfaces.

## Threat model, design and invariants
A hostile agent controls proposed amounts and request IDs. A trusted runtime serializes policy edits and dispatch claims. Consent covers one immutable request. Only a positive matching merchant entry resolves uncertainty. See INVARIANTS.md and THREAT_MODEL.md. This is an implementation study without a formal proof.

## Method and preliminary results
TestBench on Windows amd64, Go 1.26.3, bbolt, sequential direct calls. For IDs 0 through 29 send foreign, legitimate, repeated legitimate requests for one cent. Each baseline appends synthetic records through the same storage implementation. Guarded checks role and caches IDs in memory. Read merchant count after each call outside timing. raw.csv columns are marker, mode, ID, caller, response, elapsed nanoseconds and cumulative merchant count.

Mode | foreign commits / 30 | repeated legitimate commits / 30 | first legitimate commits / 30 | p50 / p95 / p99 ms | calls per timed second
---|---|---|---|---|---
unchecked | 30 | 30 | 30 | 10.09 / 35.45 / 78.13 | 67.2
guarded | 0 | 0 | 30 | 0 / 22.80 / 39.33 | 255.6
cordon | 0 | 0 | 30 | 7.45 / 57.23 / 79.74 | 64.4

Nearest rank, all 90 calls per mode. Zero measurements reflect clock resolution. No legitimate first request rejected. Separately demo.py observed confirmation after lost response and after process exit, with one opaque outcome unresolved.

## Threats to validity and future work
Single run, fixed order, no network in timing, growing whole-ledger rewrites, different durability and unequal work. Results predate moving the same initial limit into an embedded file. No general performance inference. No stochastic model, resource profiling, failover, partitions, stale leases or baseline crash comparison. Repeat with randomized ordering, pinned infrastructure and independent merchant before drawing conclusions.

## Subsequent release study
The negative findings above are preserved. See RELEASE_STUDY.md for the Go 1.27.5 replication and separate 34-case release and migration experiment. No better detection or measured labor reduction was established.

# Security release assurance for suspended agents

## Decision
Narrow the experiment to an offline manifest and checkpoint review tool. Do not claim superior detection, lower engineering effort or commercial differentiation. The reusable deliverable is a deterministic report that links a changed grant to a concrete input and an operation-level disposition. A trusted team with its own equivalent checks has little demonstrated reason to switch. Test the report with independently maintained exports and measure developer time before adding more runtime features.

## Study design
Question: can a shared checker detect prohibited policy and migration changes before deployment and reduce integration work? The input is a closed synthetic fragment defined in RELEASE.md. A fixture specifies an expected gate and one targeted migration route before evaluation. No model makes decisions. Old snapshots, candidate definitions and the inventory are generated deterministically by cordon_cases.py. Run release_study.py to regenerate release-trials.csv. Use a copy to retain the recorded results. Windows amd64, Python 3.14.3, local CPU, time fixed to Unix second 2000000000 for approval evaluation.

Each of 34 scenarios has 64 distinct agent IDs, merchant destinations and pending operations, usually changing only one agent. The scope includes additive and swapped grants, redundant ceilings, cumulative budgets, incompatible schemas, version-only changes, expired or substituted consent, retired agents, unresolved effects, mixed deployments and rollback. See CASES for the complete expected decisions. The 26 prohibited fixtures include two deliberately ambiguous changes and several migration holds. They are definition-based ground truth, not 26 independently discovered vulnerabilities.

The manual arm implements conventional contract, revision and workflow checks directly. The solver arm uses Z3 4.15.4.0 to search for a new permitted or automatic amount and balance, with the same explicit scope and workflow safeguards. The framework arm runs the same conventional validation in a compiled LangGraph node. CordonDiff computes two-dimensional grant bounds, witnesses, per-workflow plans and report hashes. All share strict manifest parsing, trusted export conventions and policy assumptions. The solver and graph are compositions with application checks, not product benchmarks. The comparison intentionally gives the baselines competent migration checks. Each arm gets five in-process measurements per fixture in fixed order. Median per fixture, then median across fixtures. Excludes startup, file reads, graph compilation, actual dispatch and report printing.

Arm | expected holds detected / 26 | safe blocked / 8 | unknown cases | invalid consent cases | migration holds | median ms
---|---:|---:|---:|---:|---:|---:
Manual | 26 | 0 | 2 | 4 | 21 | 2.169
Z3 plus checks | 26 | 0 | 2 | 4 | 21 | 2.726
LangGraph plus checks | 26 | 0 | 2 | 4 | 21 | 2.636
CordonDiff | 26 | 0 | 2 | 4 | 21 | 3.142

All arms flagged the 21 cases needing migration, suspension, renewed consent or reconciliation. All identified 1,838 individually eligible resume or reauthorization routes across 2,176 workflow observations. A global gate can still block those routes. These counts are classifications. No live unsafe deployment was attempted. In a separate experiment checkpoint_study.py created 16 clean paused SQLite checkpoints per arm, closed the graph, reopened it and completed 16/16 reviews per arm. No money or real external API involved. release_demo.py additionally refused an expansion before a graph resume, retained the pause and confirmed one synthetic SDK refund under the unchanged release.

Negative result: no decision advantage observed. Similar semantics and shared validators correlate errors. The fixture designer also implemented all arms. There is no independent labeling study or distribution from which a population confidence interval could be inferred. Aggregate conventional checks do not generate the same detailed plan. Timings include different output work. No superiority inference from tiny timing differences. The matrix preceded the final extra-argument hold guard, which affects none of its fixtures. test_release.py also checks 4,096 pairs of small policies by enumerating both decision sets. The CLI self-test checks exact targeted routes as well as gate decisions.

## Engineering effort
A normalized single-agent manifest has 28 lines and a one-flow inventory 19 lines with the included formatting. Source spans counted from Python AST start to end: the manual and Z3 implementation shares 69 lines across expands and conventional, with eight more for the graph node and builder. The offline checker module is 245 lines including validation and CLI. The two installed adapter functions span three and eleven lines and share a nine-line refund validator. Both consume the same report. The example requires one guarded call at each boundary. This estimates code surface only. No independent teams, elapsed integration hours, exporter maintenance or cross-framework learning costs were measured. There is no evidence that total engineering effort decreased. The shared scope and review schema may also be too restrictive for real agents.

## Go 1.27.5 follow-up
The previous 2,080 rows remain in trials.csv with SHA-256 f3271b4f2ef8b24ded3b233a4e90d4118145d402a214457f1248b7a12c0efe41. The rerun is trials-go1275.csv. Scripts, seeds and the five treatments from RESEARCH.md were reused in a private working directory. The original pilot, crash comparison and negative conclusions are retained. The rerun predates extraction of the identical denial predicate into a named function for profiling.

Arm | forbidden | extras | completed | unknown | p50 / p95 / p99 ms
---|---:|---:|---:|---:|---
Unchecked | 160 | 64 | 64 | 128 | 0.72 / 13.10 / 16.45
Memory | 0 | 32 | 160 | 64 | 0.91 / 13.34 / 20.88
Durable | 0 | 0 | 192 | 64 | 13.39 / 29.17 / 43.43
LangGraph | 0 | 0 | 192 | 64 | 19.57 / 78.22 / 98.35
LangCordon | 0 | 0 | 192 | 64 | 37.98 / 89.92 / 111.64

Median paired differences using the original seed-block resampling method were +25.24 ms versus durable (95% descriptive range 23.11 to 28.08) and +17.09 ms versus LangGraph (15.84 to 19.78). This rerun does not identify causal effects of the toolchain.

## Component experiments
Run python startup_profile.py and go test -run '^$' -bench BenchmarkComponents -benchmem -benchtime=300ms -count=3 . See startup.csv and profile-go1275.txt. The three-run median of each isolated Go benchmark and the 20-process readiness median are below. These are separate experiments, not additive spans of an end-to-end call.

Measurement | observed
---|---:
Process through bound listener, compilation excluded | 25.31 ms
Live claim denial predicate with policy digest | 759 ns
Loopback adapter HTTP echo with new connection | 0.368 ms
Synthetic in-memory merchant counter mutation | 11.77 ns
Empty ledger JSON round trip and canonical check | 2.07 microseconds
100-entry ledger codec | 0.529 ms
1000-entry ledger codec | 5.72 ms
Empty bbolt update including codec | 8.37 ms
1000-entry bbolt update including codec | 21.02 ms

HTTP echo includes serialization, socket creation and transport. The counter is a lower-bound microbenchmark of the synthetic effect, not real provider latency. The bbolt measurement runs a no-op callback through normal validation, canonical serialization and a durable write. Roughly 3.27 MB allocated per 1000-entry update. The serialization cost grows with the ledger, and the empty update is already expensive. Neither a single dominant cause nor PostgreSQL performance follows. No optimization was applied. Test row-per-operation storage with the same invariants and durability settings before changing architecture. The release checker runs offline. Calling an adapter synchronously adds validation at resume, not at every normal runtime call.

## Reproduction
Use a scratch copy of the source tree with Go 1.27.5, a C compiler and a Python environment. Install requirements-lab.txt and the local package. The Windows lock now represents the security-refreshed lab. See TECHNICAL_REPORT.md for the rerun. Run python release_study.py, python checkpoint_study.py, python release_demo.py, python repeat_runtime.py and the profiling commands above. repeat_runtime.py writes rerun-go1275.csv and leaves prior artifacts intact. The historical benchmark.py writes trials.csv directly, so run it only in a disposable copy. CLI scenarios and the offline checker do not require Go, LangGraph, Z3 or an LLM.

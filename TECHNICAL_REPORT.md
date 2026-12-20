# Reviewing permission changes across suspended agent workflows

**LangCordon 0.1.0.dev1 | Technical report | Experimental software**

## Finding

A common release report can describe an expanded permission, identify a specific newly allowed request and flag pending work for review. In our controlled tests it caught the same cases as the comparison implementations. We did not demonstrate a detection advantage, a reduction in developer effort or improved runtime performance. We have no evidence of production efficacy.

## Why this matters

Consider a refund approved under an earlier policy. Deployment can change the amount limit, target merchant or argument schema before dispatch. Even a valid previous decision might no longer apply. Separately, a lost response after a merchant commit makes unconditional retry unsafe. Authorization and effect recovery answer different questions.

## What was tested

The offline checker accepts a reference manifest, candidate and trusted inventory. The fragment has exact scopes, integer balances and a three-level decision (deny, require approval, allow automatically). It compares permitted and automatic sets in both directions. A concrete amount and balance can witness a difference. Changes outside declared semantics can require review. A planner classifies pending work. It never executes a migration.

The separate Go laboratory serializes the policy check and durable claim before an external call. Its local database and the synthetic merchant have separate commit points. Recovery only confirms on positive matching evidence. No universal exactly-once semantics are assumed. RELEASE.md defines the fragment. AUDIT.md describes the bounded model, trust boundary and failure assumptions.

## Release experiment

The authors specified 34 cases, including 26 expected holds and eight expected passes. Each fixture contains 64 workflow observations. Most change just one. We compared hand-written checks, a Z3 permission query combined with conventional migration checks, a LangGraph node running those conventional checks, and CordonDiff. These comparisons use the same validation and trusted export assumptions. They do not measure all uses of the underlying products.

Release validation rerun on Windows amd64, CPython 3.14.3. Five in-process measurements per case. Median of fixture medians, excluding graph compilation, I/O and dispatch.

| Implementation | Holds found | False holds | Median ms |
|---|---:|---:|---:|
| Manual | 26/26 | 0/8 | 2.161 |
| Z3 plus checks | 26/26 | 0/8 | 2.183 |
| LangGraph plus checks | 26/26 | 0/8 | 2.782 |
| CordonDiff | 26/26 | 0/8 | 3.149 |

All four identified two unknown cases, four invalid consent cases and 21 cases requiring a migration hold. These categories overlap. Each resumed 16/16 unchanged review checkpoints in a separate SQLite-backed exercise. The synthetic lab also showed a wider grant blocked before resume and an unchanged release completing a refund. A plan is a recommendation and does not prove safe live migration.

## Runtime experiment

Go 1.27.5. Each treatment saw the same 13 scenarios over 32 deterministic seeds, including redelivery, permission revocation, missing acknowledgements, concurrent lookup and restart. Each arm had 160 forbidden and 256 permitted cases. Completed means confirmed with exactly one observed merchant commit. The new run used the refreshed lab environment.

| Implementation | Forbidden cases with commit | Extra commits | Completed | Unknown | p50 / p95 / p99 ms |
|---|---:|---:|---:|---:|---|
| Unchecked | 160 | 64 | 64 | 128 | 0.64 / 1.74 / 16.18 |
| Memory middleware | 0 | 32 | 160 | 64 | 0.84 / 3.18 / 15.44 |
| Durable middleware | 0 | 0 | 192 | 64 | 12.38 / 29.78 / 41.25 |
| LangGraph plus durable | 0 | 0 | 192 | 64 | 17.97 / 80.02 / 98.97 |
| LangCordon | 0 | 0 | 192 | 64 | 51.39 / 119.50 / 152.72 |

For each durable treatment, 32 unresolved operations committed without an available lookup and 32 disconnected before commit. The checker could not distinguish those outcomes through the available interface. Preserving uncertainty costs completion. In the independent child-exit exercise, both durable comparators and LangCordon produced one merchant commit after recovery. Both volatile arms produced two.

The prior Go 1.27.5 run measured 37.98 ms median for LangCordon and 13.39 ms for durable middleware. In this rerun the median paired time difference across seed blocks was +38.85 ms (descriptive 95% bootstrap interval +36.25 to +41.94). See compare_runs.py for the 5,000-resample procedure. This variation and unequal process, transport and storage boundaries preclude a causal performance claim. No timer result should be used as a production capacity estimate.

## Reproduction and limits

Use RUNBOOK.md in a scratch copy. Release validation rows are in evidence/release-trials.csv, evidence/checkpoint-trials.csv and evidence/rerun-go1275.csv. Earlier raw.csv, trials.csv, trials-go1275.csv, checkpoint-trials.csv and release-trials.csv are unchanged. RESEARCH.md and RELEASE_STUDY.md document prior experiments, citations, scenarios and denominators.

There were no independent annotators, production accounts, live customers or measured engineer-hours. Deterministic examples are not a representative population of failures. The model checks a small abstraction only. The model-driven lab supplied an injected customer note, and a local model proposed 9,999 cents instead of 700. The supervisor withheld the mismatched request before Go. That single observation is not an attack success rate. The checker trusts declared semantics and complete inventory. It has no authenticated live exporter or distributed handoff protocol.

The next useful experiment is to have independent developers integrate the report into unfamiliar workflows, compare time and error rates with their established review process, and submit new counterexamples. Until then the value of a shared review format remains a hypothesis.

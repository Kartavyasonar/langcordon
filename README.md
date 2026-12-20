# LangCordon

**0.1.0.dev1 - Experimental research preview - Apache-2.0**

A refund agent can pause for approval on Friday and resume on Monday under a different policy. Which actions became possible over the weekend? Can the old approval still be used? What if the merchant processed the refund but the response never arrived?

LangCordon compares two declared releases and a snapshot of unfinished work. Its offline CLI identifies permission changes, shows a concrete example when it can, and recommends a next step for each workflow. A separate Go laboratory demonstrates live authorization and recovery with synthetic refunds.

**Use this preview for local evaluation with synthetic data.** It has no production identity provider, authenticated inventory export or atomic deployment mechanism. It cannot establish that a tool's code matches its manifest.

## Try the release gate

Use the full source archive for the JSON examples. From the extracted repository root, with Python 3.11-3.14 in a fresh virtual environment, run

```sh
python -m pip install .
langcordon test
langcordon verify-release release.json release.json inventory.json
langcordon verify-release release.json expansion.json inventory.json
```

The self-test runs 34 scenarios. The first comparison passes. The second intentionally exits **1**. The proposed per-refund ceiling rises from 1,000 to 1,500 cents. A 1,001-cent refund for scope `east` now falls within the ceiling and still needs approval. The report names `team-0` and flags `op-0` for reauthorization. A blocked release must stay blocked even if an individual workflow could proceed after a new decision.

The CLI needs no model, API key, Go installation, database or third-party Python runtime package. Building from source needs the pinned build backend. A prebuilt wheel can be installed offline. The wheel includes the SDK and self-test. The Python source distribution adds JSON examples. Research data and the Go lab ship in the full repository archive.

## Use it in Python

Run this example from the same directory after installation.

```python
from cordondiff import assess, read

report = assess(read("release.json"), read("expansion.json"), read("inventory.json"))
print(report["gate"])                              # block
print(report["agents"]["team-0"]["witnesses"][0]["cents"])  # 1001
print(report["workflows"]["op-0"]["route"])       # reauthorize
```

## What to run

| Command | Purpose |
|---|---|
| `langcordon scan release.json` | Validate the supported manifest shape |
| `langcordon diff release.json expansion.json` | Inspect changes without an inventory |
| `langcordon migration-plan release.json expansion.json inventory.json --json` | Get per-operation guidance |
| `langcordon verify-release release.json expansion.json inventory.json --config gate.json` | Enforce the configured release rule |
| `langcordon test` | Run the embedded deterministic examples |

Use **verify-release** in automation. Exit 0 means pass, 1 means policy block and 2 means invalid input or usage. Treat every nonzero status as a stop. Analysis commands can print a block with exit 0. Append `--json` for structured output. Keep the checker, reference inventory and gate configuration under separate trusted control.

## Architecture

```text
Trusted source release + candidate manifest + inventory
                         |
                  Python CordonDiff
                         |
            witnesses + plan + gate result
                         |
              reviewer / existing workflow
                         |
       Python SDK --> Go runtime --> synthetic merchant
                         |
                    bbolt or PostgreSQL
```

The top half is an offline analysis. It neither changes runtime policy nor resumes an operation. The optional SDK and LangGraph adapters check the plan before handing control back to the caller. The Go runtime owns a separate, fixed refund policy. It does not load the release manifest. Live authorization remains necessary.

## Scope and guarantees

* In the declared fragment, compare exact scopes, a credential flag, positive integer cents, reserved balance, a per-action ceiling, cumulative budget and approval threshold. Equivalence concerns allowed and automatic decisions only.
* The planner holds uncertain effects for reconciliation. It treats mixed generations, stale snapshots, rollback, incompatible schemas and changed permissions conservatively. Its guidance assumes complete trusted input and exclusive ownership during handoff.
* The Go lab checks identity, approval expiry and live policy under a serialized claim. It persists the claim before dispatch. A positive matching lookup can confirm an uncertain result. Missing evidence may leave an operation unresolved indefinitely.
* A digest identifies bytes. It does not authenticate an exporter. The checker cannot see hidden credentials or undeclared tool behavior. A compromised trusted runtime, host or merchant can defeat these controls. There is no general exactly-once guarantee or native Python sandbox.

## What the experiments found

| Experiment | Observed result |
|---|---|
| 34 release fixtures | Manual checks, Z3 plus checks, LangGraph plus checks and CordonDiff each blocked 26 expected holds and passed eight safe cases |
| Reopened review checkpoints | Each approach resumed 16 of 16 unchanged reviews |
| 2,080 synthetic runtime trials, Go 1.27.5 | Durable middleware, LangGraph with durable claims and LangCordon each recorded zero forbidden commits and zero extra commits, with 64 unknown outcomes per arm |
| Median runtime latency | Durable middleware 13.39 ms, LangGraph 19.57 ms, LangCordon 37.98 ms |

**No measured safety advantage over competent durable middleware or reduction in developer effort was established.** The fixture authors implemented all treatments. Latencies include different storage and process boundaries. These historical measurements predate the release dependency refresh. In the release validation rerun, safety counts matched and the median for LangCordon was 51.39 ms versus 12.38 ms for durable middleware.

## Where to go next

In the full repository start with [QUICKSTART.md](QUICKSTART.md). See [RELEASE.md](RELEASE.md) for semantics, [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md) for evidence, [RUNBOOK.md](RUNBOOK.md) for the optional lab and [EVALUATION.md](EVALUATION.md) to try the integration exercise. Read [THREAT_MODEL.md](THREAT_MODEL.md) and [SECURITY.md](SECURITY.md) before running experiments. Contributions are welcome under [CONTRIBUTING.md](CONTRIBUTING.md). See [LICENSE](LICENSE) and [DEPENDENCIES.md](DEPENDENCIES.md).

This is a local preview. No hosted service or public package availability is assumed.

# CordonDiff v1 semantics and audit

The legacy diff.py proves inclusion of [1, limit] on fresh state. The old "paused" message is advice, not an inspection of a checkpoint. The Go runtime loads limit.json only on first initialization. A manifest is a trusted description, never a way to change live authority. A passing comparison is conditional on faithful manifests and complete snapshot exports.

## Decision domain
A release contains a positive generation and an agent map. Each agent names one versioned tool contract. Model separate grants as separate agents. Policy inputs are exact tenant scopes, credential availability, integer cents x and already reserved cents b. Both range from 0 to 10000 with x positive. Decision levels are denied, requires consent and automatic. Allow requires credential, membership, x <= limit and b + x <= budget. Automatic additionally requires b + x <= auto. Absent agents deny. Inclusion compares both allowed sets and automatic sets. For each scope the observable boundaries for each set are (min(limit,cap),cap), with cap equal to budget or min(auto,budget). An empty set has both coordinates zero. At b=0 the first coordinate is reachable, at x=1 the second is reachable. These witnesses prove componentwise inclusion is necessary and sufficient. Compare both directions, including mixed changes. Generation and policy revision are metadata for this proof.

Exact tool ID, effect, destination, input and output field maps define the comparison context. Map entries are required primitive fields, closed objects only. Changed schemas or tool IDs require explicit migration. Destination or effect changes break continuity and grant a new target when enabled. Changed semantics identifiers or recovery promises are unknown. A version-only update under the same declared semantics is policy-equivalent but requires live reauthorization and fresh consent for previously approved work. No equivalence of code, side effects, credentials or arbitrary JSON Schema is inferred. No wildcard, deny exception, dynamic condition or execution of manifest content.

## Snapshot and precedence
Inventory is separate from candidate code. It binds a source release digest, active generations, workflow IDs, original and proposed amounts, owner scope, prior reservations, state and approval evidence. Evaluate at an explicit Unix second or current time. Approval binds the full source agent including policy and tool versions, operation, parameters, scope, reservations, generation and expiry. Hashes identify trusted records and do not authenticate them.

Never resume dispatching or unknown effects. Reconcile through the original adapter even on rollback. Only a verified pre-dispatch cancelled or removed workflow with no claims or reservations of its own can be retired. Unknown provenance, mixed writers and rollback hold live work. A rollback must be reissued as a new forward generation after fencing and inventory reconciliation. Changed schemas or destinations need migration. Unknown semantics, revocation and exhausted budgets suspend. Changed parameters invalidate prior consent. Authorized work may require new consent, a new authorization check or ordinary resume. Every route still passes through live enforcement. The planner never mutates a checkpoint, terminates a process, issues an approval or replays an effect. Freeze writers and recheck snapshot identity before acting. Reports are point-in-time observations.

## Install and run
From the full source folder use Python 3.11+ in a fresh virtual environment. Install with `python -m pip install .` or install the supplied wheel. Use `python -m pip install -r requirements-lab.txt` for optional research and graph demos. Build the Python artifacts with `python -m pip install build==1.3.0` and `python -m build`. The wheel contains the offline CLI, fixture suite, client and adapters. Demos, Go server and JSON fixtures are in the full source archive. No automatic publishing step.

```sh
langcordon scan release.json
langcordon test
langcordon diff release.json expansion.json
langcordon migration-plan release.json expansion.json inventory.json --json
langcordon verify-release release.json release.json inventory.json --config gate.json
langcordon verify-release release.json expansion.json inventory.json --config gate.json --json
```

The last command intentionally exits 1. Valid analysis commands exit 0 even when displaying blockers. Invalid documents exit 2. Use verify-release for gating. Default block_expansion is true. Only a trusted operator can select the gate configuration. Disabling that switch does not waive a breaking change, unknown change or unsafe workflow. Scan validates shape only. Use --at solely to reproduce historical analyses. Never use a caller-selected time for live approval. Input must be trusted JSON without duplicate keys. No signatures, ownership verification or attestation of the exports are supplied.

Inspect release.json, inventory.json and gate.json for exact schemas. Logical destination identifiers are trusted names, not URLs. Version, effect and semantics IDs are literal strings. Scopes are sorted unique principal partitions. One scope must represent the actual tenant/user/resource context. Bind that mapping outside this example. Only cents can vary in live workflow proposals. Contracts with extra required parameters are comparable structurally but a paused operation under such a contract remains suspended. Order identity is fixed to order-1 in the SDK. A source digest is SHA-256 of sorted compact JSON with ASCII escaping. Use cordondiff.digest and binding only on trusted exported facts. Approval expiry is exclusive. No secret values belong in these files.

## Integration
Keep the existing LangGraph review node and assign one immutable operation ID per thread. The adapter example assumes a trusted snapshot, a single writer and a lock covering the check and resume. It does not implement a distributed lock. Load current snapshots inside that lock. The graph adapter checks the pending node and amount. The SDK adapter derives the proposal from the verified operation. Neither adapter performs a migration or grants operator consent.

```python
from cordondiff import read
from cordon_adapter import resume_graph, resume_sdk

old, new, inv = map(read, ("release.json", "release.json", "inventory.json"))
args = (old, new, inv, "op-0", "team-0", "east")
if resume_graph(existing_graph, *args)["approved"]:
    receipt = resume_sdk(existing_client, *args)
```

Run python release_demo.py for the complete example with local Go and existing review workflow. The optional graph dependencies follow the [LangGraph interrupt contract](https://docs.langchain.com/oss/python/langgraph/interrupts). The mcp_contract helper imports a narrow subset of [MCP tool definitions](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) with name, inputSchema and outputSchema. Closed objects with required scalar fields only. Reject unrecognized fields and annotations. Supply trusted policy and effect metadata separately. No live MCP transport.

## CI and deployment constraints
The release-assurance job reads the checker, inventory, manifest and gate settings from the base commit for pull requests. Candidate fields cannot disable that policy. A second pass checks that the candidate inventory matches the candidate release. A safe change also needs a refreshed candidate inventory. For a new repository first establish a reviewed baseline on the protected branch. A missing base fails closed. Require this workflow independently of candidate changes and prevent untrusted edits to workflows. Push checks validate consistency only. Hosted Actions and branch protection have not been exercised. The repository inventory is an example, not a live database export. A production controller would need authenticated exports, complete writer enumeration, identity mapping, epoch fencing and an atomic handoff to live enforcement. The Go binary does not automatically consume release.json. See RELEASE_STUDY.md for evidence and limitations.

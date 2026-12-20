# Local refund boundary
Assume hostile application requests, trusted Go binary, local operator, clock, private storage and synthetic merchant. Run separately under distinct OS identities for actual isolation. Same-account demos have no host security.

Threat / asset | Capability at boundary | Required control | Test plan | Residual
---|---|---|---|---
Prompt or retrieval injection / funds | SDK chooses arbitrary tool or bytes | exact typed allowlist | malformed requests | valid intent abuse
Compromised SDK or confused deputy / credentials | caller impersonates admin | separate bearer roles, fixed principal mapping | swap tokens | stolen bearer usable
Tenant leak / receipts | guess another ID | scope before lookup | foreign token | timing
Approval replay or substitution / consent | race requests | bind immutable operation and consume under lock | parallel resume and mutate | compromised operator
Stale policy, downgrade or TOCTOU / funds | resume after change | serialize revisions with claims | revoke then resume | dispatched work survives
Malicious MCP or merchant / outcome | lie about success | exclude arbitrary tools, trust synthetic ledger only | lose response | dishonest merchant outside scope
Dependencies or insider / integrity | replace binary or state | review build, restrict files | scan and mutate evidence | trusted host can forge
Flood / availability | slow clients | deadlines and body bounds | oversized input | saturation
Evidence deletion / history | rewrite export | verify against separately retained digest | change and truncate | anchor loss


The optional HTTP lab and guest extend this model only as described in [AUDIT.md](AUDIT.md). Native code, supervisor, runtime, model server process, Wasmtime, OS and merchant host are trusted. Model output remains untrusted.

## Release assurance
Protect the reference manifest, workflow inventory, clock, policy mapping, validator code and gate settings from candidate authors. Missing inventory entries, a dishonest semantics ID, replacing both manifest and digest or code changes outside the declared fragment can hide risk. CI must execute trusted code with trusted baseline exports. Untrusted MCP metadata never grants authority. The offline CLI cannot prevent simultaneous writer changes. Recheck under exclusive ownership and keep runtime authorization in place. See RELEASE.md.

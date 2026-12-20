# Security policy

## Status
0.1.0.dev1 is an experimental preview for isolated, synthetic evaluation. There is no production support commitment, patch SLA or maintained stable branch. The current development line is the focus for fixes.

## Reporting
Use **Security - Report a vulnerability** on the official repository if private reporting is enabled. If unavailable, request a private contact from a maintainer without posting vulnerability details. No monitored email address is claimed. Never include live credentials, personal data or real customer inventories.

Provide the exact version, operating system, minimal synthetic reproduction, expected invariant, observed result and likely impact. Avoid public exploit details while maintainers assess a fix. Do not test third-party services.

## Safe use
* Keep credentials, the baseline manifest, inventory, clock, gate policy and CI definition under trusted control. A hash detects differences only against a trusted reference.
* Isolate the laboratory. Do not expose its HTTP listeners, run untrusted native code alongside them or use real merchant credentials. Keep graphical review and model experiments separate from authorization.
* An inventory must be complete and frozen for the review. Refresh it before handoff. Hold uncertain operations until authoritative reconciliation. A missing receipt cannot authorize a retry.
* Only verify-release enforces a nonzero policy exit. Treat every error as a stop. Never use a user-supplied clock, gate config or modified checker as the authority in CI.
* The automated tests modify database rows and can stop their own disposable server. Use temporary storage only. The optional model server must be local.

See THREAT_MODEL.md and AUDIT.md. A clean scanner run is not a security guarantee.

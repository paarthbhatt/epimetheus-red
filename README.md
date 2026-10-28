# Epimetheus Red

**Scoped security testing for AI applications and autonomous agents.**

Epimetheus Red is a single-operator assessment backend, local dashboard and CLI.
It combines six adapter integrations with a unified finding/evidence model and a
SQLite security graph. Integration does not mean every engine runs, completes,
or fully tests every target.

**Current policy and known implementation gaps:**
[`docs/CURRENT-CAPABILITY-CONTRACT.md`](docs/CURRENT-CAPABILITY-CONTRACT.md).
Customer publication stays blocked until the campaign and its evidence satisfy
that contract; this repository's historical samples are not an attestation.

## Assessment workflow

```text
Authorized target (repo / endpoint / MCP / supplied trace)
  → bounded discovery and relevant engine selection
  → candidates and control-posture observations
  → real LLM adjudication + same-target reproduction
  → explicit publication gate
  → eligible report / Trust Center, or operator-only diagnostics
  → reviewed fix guidance + evidence-bound same-target retest
```

### Integrations and limits

| Integration | Assessment contribution | Important boundary |
|---|---|---|
| Guardiant | Source/AI scan candidates | Real AI execution required; static fallback is degraded, not customer output |
| Entropy | Firewall screening and endpoint probes | Policy screening and heuristic non-refusal are not confirmed exploits |
| Leviathan | Adversarial model campaigns | Offline/mock targets and keyword judges are unverified diagnostics |
| Atreides | MCP/tool discovery, policy decisions and receipts | Tool exposure or a policy receipt alone does not prove an authz bypass |
| Agentyc | Analysis of supplied runtime traces | Self-reported traces do not prove agent execution |
| Hunter | Bounded, scope-checked URL recon and candidate playbooks | Not complete execution of the manual bug-bounty methodology |

Only engines applicable to the authorized target should run. Record not-applicable
reasons separately from requested engines that failed or could not execute.

## Finding and publication policy

A customer **confirmed vulnerability** requires successful real LLM adjudication
and same-target reproduction of the claimed harmful behavior, with retained
execution evidence and an eligible persisted campaign attestation.

**Code-review confirmed (not runtime-proven)** is a separate evidence tier: real
LLM adjudication, a mechanically verified source snippet and target/source identity
are required. Do not call it runtime-confirmed or merge its count into dynamic
vulnerability totals. Static-only hits, `needs_review`, suspected false positives,
policy evaluations and self-reported traces remain diagnostic candidates/posture.

A **degraded or incompletely verified run must not produce or expose customer
reports, Trust Centers, exports, clean-posture claims or verified-fix badges**.
Disclosure is not permission to ship. A `fixed` claim requires an eligible baseline,
same target, recorded changed state and successful replay of the original exploit;
scanner disappearance, unchanged source, missing targets and timeouts do not prove
remediation. See the current contract for the complete gate and known gaps.

## Repository layout

```text
epimetheus-red/
├── platform/                 # orchestration, CLI, REST API, graph and local dashboard
├── engines/                  # five upstream Git submodules
│   ├── Guardiant/
│   ├── entropy-firewall/
│   ├── leviathan/
│   ├── Atreides/
│   └── Agentyc/
├── docs/                     # current contracts + labelled historical reviews/plans
├── gtm/                      # sales policy, research, source site and generated site
└── scripts/                  # local setup / operator run helpers
```

Hunter is platform code, not a sixth upstream submodule. Submodule availability
and successful execution must be checked during setup; one parent clone alone does
not attest that the engines are usable. Source provenance is in
[`docs/ENGINE-SOURCES.md`](docs/ENGINE-SOURCES.md).

## Local setup

Requirements: Python 3.11+, Node 20+, pnpm 9+ for engine setup. The marketing site
has its own Node requirements in `gtm/site-app/README.md`.

From the repository root:

> **Windows note:** some files under `external-validation/results/` have paths longer than
> the default Windows `MAX_PATH`. Before cloning on Windows, run
> `git config --global core.longpaths true`.

```bash
./scripts/setup.sh
./scripts/run-local.sh
```

The launcher reads local configuration and prints an operator key; run it privately,
not in shared logs. Open `http://127.0.0.1:8099` and enter the key. Data routes require
operator authentication. Configure the approved model backend privately; never commit
or paste credentials. An AI-enable flag or successful CLI exit is not proof of a
successful, publishable assessment. See [`platform/README.md`](platform/README.md)
and [`docs/OPERATIONS.md`](docs/OPERATIONS.md).

## Safety and product stage

`platform/app/runtime/sandbox.py` supplies best-effort POSIX subprocess resource
**containment, not container or microVM isolation**. Read-only mounts, egress
allowlists, credential isolation, encrypted evidence retention and customer security
isolation must be provisioned and verified externally by the operator. Separate
SQLite files are not multi-tenant SaaS isolation.

Hosted customer accounts/billing, automatic patch PRs and always-on monitoring are
not current promises. Suggested fixes require engineering review; no direct changes
to client environments without explicit authorization. Coverage is bounded and
model-dependent; no zero-FP, complete-security or certification claim is made.

## Research, samples and frameworks

The [launch film](brag-output/brag.mp4) and SupportBot teardown are **historical
stub-demo material**, not proof of a real model-driven refund or current fix
verification. The intentionally vulnerable target is separate product-external
demo code and must never be deployed. Legacy customer sample reports and Trust
Center metrics are withheld from the public site.

- [`docs/CURRENT-CAPABILITY-CONTRACT.md`](docs/CURRENT-CAPABILITY-CONTRACT.md) — current publication policy and known implementation gaps
- [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) — current evidence rules + historical measurement limits
- [`docs/ONBOARDING-CHECKLIST.md`](docs/ONBOARDING-CHECKLIST.md) — fail-closed client run card
- [`docs/compliance-mapping.md`](docs/compliance-mapping.md) — historical framework research, not conformance or an attestation
- [`docs/ENGINE-SOURCES.md`](docs/ENGINE-SOURCES.md) — upstream provenance and update policy
- [`docs/engines/`](docs/engines/) — upstream engine reviews, not platform capability attestations
- [`docs/planning/`](docs/planning/) — historical planning archive, labelled and not current promises
- [`docs/VISION.md`](docs/VISION.md) and dated audits — labelled historical context, not current promises

## License

MIT, subject to each upstream engine's own license and attribution notices.

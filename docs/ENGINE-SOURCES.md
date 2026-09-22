# Vendored engine sources

This repository vendors the source code of five engines so a single clone contains the complete Epimetheus Red product. They are embedded source copies, **not Git submodules**; the platform must not require a user to clone any other repository to run the core assessment workflow.

## Source provenance

| Vendored path | Upstream repository | Role | License / notes |
|---|---|---|---|
| `engines/Guardiant` | https://github.com/paarthbhatt/Guardiant | code-security AI agent swarm | Upstream project license applies |
| `engines/entropy-firewall` | https://github.com/paarthbhatt/entropy-firewall | prompt-injection / jailbreak firewall | Upstream project license applies |
| `engines/leviathan` | https://github.com/paarthbhatt/leviathan | adversarial red-team engine | Upstream project license applies |
| `engines/Atreides` | https://github.com/paarthbhatt/Atreides | MCP authorization engine | Upstream project license applies |
| `engines/Agentyc` | https://github.com/paarthbhatt/Agentyc | runtime observation / incident replay | Upstream project license applies |

## Vendor policy

- Do not add nested `.git` directories, Git submodules, credentials, build artifacts, dependency folders, or generated runtime data under `engines/`.
- Each engine's source must retain its license, README, and attribution notices.
- Engine changes made for Epimetheus compatibility are committed in this repository with a clear prefix such as `vendor(guardiant): ...`; upstream fixes should additionally be contributed to their original repository when appropriate.
- Update an engine only through a reviewable vendor-sync commit that records the upstream commit/tag/source date in its commit body.
- The platform is the only component that may depend on vendored engine paths. Dashboard/API code must depend only on the platform's normalized `Finding` contract.

## Why vendor instead of submodules

The product requirement is one clone, one repository, and no hidden clone steps. Git submodules would preserve upstream boundaries but force every operator to initialize/update them correctly; that is operationally fragile for client assessments. Source vendoring makes the runtime deterministic while preserving upstream provenance here.

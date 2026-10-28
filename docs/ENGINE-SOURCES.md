# Engine sources and vendor policy

This repository brings in the five engines as **Git submodules** (recorded in
`.gitmodules` and the Git index with mode `160000`); a recursive clone
(`git clone --recurse-submodules`) or `git submodule update --init --recursive`
provides the complete product. They are not embedded vendored source copies, and
the platform must not require a user to clone any other repository to run the
core assessment workflow. Hunter is platform code, not an additional upstream
submodule. Initialize/build required engines during setup and verify actual
availability; this claims audit made no remote-availability or model-provider
checks.

| Local path | Upstream repository | Role | License |
|---|---|---|---|
| `engines/Guardiant` | https://github.com/paarthbhatt/Guardiant | code-security AI agent swarm | MIT (per upstream README; LICENSE file missing upstream — tracked as a gap) |
| `engines/entropy-firewall` | https://github.com/paarthbhatt/entropy-firewall | prompt-injection / jailbreak firewall | MIT |
| `engines/leviathan` | https://github.com/paarthbhatt/leviathan | adversarial red-team engine | MIT |
| `engines/Atreides` | https://github.com/paarthbhatt/Atreides | MCP authorization engine | MIT |
| `engines/Agentyc` | https://github.com/paarthbhatt/Agentyc | runtime observation / incident replay | Apache-2.0 |

## Vendor policy

- Engines are pinned by submodule commit; updates go through a reviewable `chore:` bump recording the upstream commit/tag/date in its commit body.
- Submodule updates require an explicitly reviewed revision change; do not silently track remote HEAD.
- Each engine's source retains its license, README, and attribution notices at its pinned commit.
- The platform is the only component that may depend on engine submodule paths. Dashboard/API code must depend only on the platform's normalized `Finding` contract.
- Keep credentials, dependency/build/runtime artifacts and local evidence out of source control.

Upstream READMEs and `docs/engines/` reviews describe **vendor engine behavior or
historical proposed integration**, not current Epimetheus customer capabilities.
Standalone auth, tracing, containers or signed receipts do not imply the platform
integrates/enforces them. Current eligibility and limits are in
[CURRENT-CAPABILITY-CONTRACT.md](CURRENT-CAPABILITY-CONTRACT.md).

# Engine submodule sources

This repository brings in the five engines as **Git submodules** (`.gitmodules`); a recursive clone (`git clone --recurse-submodules`) or `git submodule update --init --recursive` provides the complete product. The platform must not require a user to clone any other repository to run the core assessment workflow.

## Source provenance

| Local path | Upstream repository | Role | License |
|---|---|---|---|
| `engines/Guardiant` | https://github.com/paarthbhatt/Guardiant | code-security AI agent swarm | MIT (per upstream README; LICENSE file missing upstream — tracked as a gap) |
| `engines/entropy-firewall` | https://github.com/paarthbhatt/entropy-firewall | prompt-injection / jailbreak firewall | MIT |
| `engines/leviathan` | https://github.com/paarthbhatt/leviathan | adversarial red-team engine | MIT |
| `engines/Atreides` | https://github.com/paarthbhatt/Atreides | MCP authorization engine | MIT |
| `engines/Agentyc` | https://github.com/paarthbhatt/Agentyc | runtime observation / incident replay | Apache-2.0 |

## Vendor policy

- Engines are pinned by submodule commit; updates go through a reviewable `chore:` bump recording the upstream commit/tag/date in its commit body.
- The platform is the only component that may depend on engine submodule paths. Dashboard/API code must depend only on the platform's normalized `Finding` contract.
- Each engine's source retains its license, README, and attribution notices at its pinned commit.

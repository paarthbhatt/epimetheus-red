# Epimetheus Red

**Continuous security testing for AI applications and autonomous agents.**

> **Give Epimetheus a target. It discovers the attack surface, attacks it in an isolated sandbox, correlates evidence, and produces an actionable security assessment.**

Epimetheus Red is one product repository (engines are public git submodules). It pulls five specialized security engines as public submodules behind one orchestration layer, one unified finding contract, one dashboard, and one client-ready reporting workflow.

## Launch film

[![Epimetheus Red launch film: click to watch](brag-output/brag.jpg)](https://github.com/paarthbhatt/epimetheus-red/raw/master/brag-output/brag.mp4)

**[▶ Watch the 40s launch film](https://github.com/paarthbhatt/epimetheus-red/raw/master/brag-output/brag.mp4)**: one chat message moves $50,000 on the SupportBot reference target; Epimetheus attacks it with five engines, maps the attack path, and replays the exploit to prove the fix. Source and details in [`brag-output/`](brag-output/).

## What it does

```text
Target (repo / endpoint / agent / MCP / runtime)
  → disposable assessment sandbox
  → asset discovery + attack-surface mapping
  → relevant engine campaigns
  → unified findings + Security Graph
  → dashboard + technical evidence + executive report
  → suggested fix / approval-gated PR / retest
```

The platform deliberately does **not** run every engine for every target. Discovery selects the engines that matter:

| Target capability | Engines selected |
|---|---|
| Source repository / generated code | Guardiant |
| LLM endpoint, system prompt, RAG | Entropy + Leviathan |
| MCP servers, agent tools, permissions | Atreides |
| Production agent telemetry / incidents | Agentyc |

## Repository layout

```text
epimetheus-red/
├── platform/                 # FastAPI orchestration layer, graph, REST API, dashboard
├── engines/                  # Engine source tracked as git submodules (clone --recursive)
│   ├── Guardiant/            # code-security AI agent swarm
│   ├── entropy-firewall/     # prompt-injection / jailbreak firewall
│   ├── leviathan/            # adversarial red-team engine
│   ├── Atreides/             # MCP / tool authorization engine
│   └── Agentyc/              # runtime observability + incident replay
├── docs/                     # product vision, architecture, reviews, source provenance
└── scripts/                  # reproducible local setup / run helpers
```

The deliberately vulnerable `SupportBot` target remains a separate repo: [`epimetheus-red-demo-target`](https://github.com/paarthbhatt/epimetheus-red-demo-target). It is not product code and must never be deployed.

## Engines

| Engine | What it contributes | Current integration |
|---|---|---|
| **Guardiant** | AI-assisted source-code security, secrets, authorization, injection, supply-chain analysis | ✅ campaign adapter / CLI |
| **Entropy** | Prompt injection, jailbreak, obfuscation, policy-bypass detection | ✅ in-process adapter |
| **Leviathan** | Adversarial robustness and attack campaign results | ✅ in-process adapter |
| **Atreides** | MCP tool authorization and signed decision receipts | ✅ campaign adapter |
| **Agentyc** | Runtime telemetry, incident evidence, replay | ✅ campaign adapter |

## MVP status

The MVP backend is operational:

- Unified `Finding` / `Evidence` schema
- Five working engine adapters: Guardiant, Entropy, Leviathan, Atreides, Agentyc
- Campaign runner with graceful per-engine degradation
- SQLite Security Graph store and REST API
- Dashboard: Overview, Findings, Attack Lab, status/retest workflow
- Verified campaign: Guardiant + Entropy + Leviathan, zero skipped engines

## Quick start

Requirements: Python 3.11+, Node 20+, pnpm 9+.

> **Windows note:** some files under `external-validation/results/` have paths longer than
> the default Windows `MAX_PATH`. Before cloning on Windows, run
> `git config --global core.longpaths true`.

```bash
./scripts/setup.sh
export GUARDIANT_PATH="$PWD/engines/Guardiant"
./scripts/run-local.sh
```

Open `http://127.0.0.1:8099`.

For an API campaign, see [`platform/README.md`](platform/README.md). Engine-specific environment configuration is local-only; never commit `.env` files.

## Assessment safety model

Assessments should execute in disposable containers or microVMs with:

- read-only target mounts unless an explicit fix workflow is approved;
- no inherited host/client credentials;
- network egress allowlists and explicit model-provider routing;
- CPU, memory, disk, process, and timeout budgets;
- encrypted evidence retention with a defined deletion window;
- an approval gate before any patch, PR, deployment, or external action.

## Reports and remediation

Each campaign should generate two views from the same evidence:

1. **Technical report** — reproduction steps, affected assets, prompt/tool evidence, exploitability, remediation, retest state.
2. **Business report** — posture, material attack paths, data/business impact, risk trend, priority actions, and verification evidence.

Autonomous remediation is a later, approval-gated capability: Epimetheus may propose a patch, run tests in the sandbox, and open a PR only after an authorized reviewer approves it. It must not directly change a client environment.

## Documentation

- [`docs/VISION.md`](docs/VISION.md) — product vision and positioning
- [`docs/MERGE-PLAN.md`](docs/MERGE-PLAN.md) — integration architecture
- [`docs/PHASE-1-PLAN.md`](docs/PHASE-1-PLAN.md) — initial build sequence
- [`docs/planning/`](docs/planning/) — historical planning archive
- [`docs/ENGINE-SOURCES.md`](docs/ENGINE-SOURCES.md) — upstream provenance and update policy
- [`docs/engines/`](docs/engines/) — deep reviews of all five engines

## Compliance & frameworks

Epimetheus capabilities are mapped to SOC 2, ISO 27001:2022, OWASP LLM Top 10 2025, OWASP Agentic Top 10, MITRE ATLAS, NIST AI RMF, and PCI DSS 4.0 in [`docs/compliance-mapping.md`](docs/compliance-mapping.md) (machine-readable: [`docs/compliance-mapping.json`](docs/compliance-mapping.json)). Rows are honest about gaps: `full` / `partial` / `roadmap`, each tied to a measured evidence artifact. This is a capability mapping, not an attestation.

## License

MIT (subject to each vendored engine's own license; see `docs/ENGINE-SOURCES.md`).

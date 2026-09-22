# Epimetheus Red

**The continuous security testing platform for AI applications and autonomous agents.**

> "GitHub Actions for attacking your AI before attackers do."

Epimetheus Red connects to an AI application once, then continuously discovers, attacks, and proves the security of it — code, models, prompts, and agent behavior — surfacing everything through one unified findings model.

This repository is the **umbrella / documentation home**. The platform and each engine live in their own repositories.

## Architecture

Epimetheus Red is a thin orchestration layer that **wraps five existing engines** rather than reimplementing them. Each engine stays its own repo, its own language, its own tests; the platform invokes them and normalizes their output into a single `Finding` schema, connected by a Security Graph.

```
                ┌─────────── orchestration layer (new) ───────────┐
   connect ───▶ │  discovery → unified findings → security graph   │
  repo + AI      │                     │                           │
  endpoint        │   engine adapters (map → unified Finding)      │
                └───────────────────────┬──────────────────────────┘
                          │             │             │
             in-process import      subprocess      HTTP gateway
                        │               │               │
          Guardiant(TS)   Entropy(Py)  Leviathan(Py)  Atreides(TS)  Agentyc(Py)
```

## The five engines

| Engine | Role | MVP status |
|--------|------|------------|
| [**Guardiant**](https://github.com/paarthbhatt/Guardiant) | Code-security (AI agent swarm: auth, secrets, injection, supply-chain) | ✅ wired (CLI subprocess) |
| [**entropy-firewall**](https://github.com/paarthbhatt/entropy-firewall) | Prompt-injection / jailbreak / PII-leakage firewall | ✅ wired (in-process) |
| [**leviathan**](https://github.com/paarthbhatt/leviathan) | Adversarial red-team / robustness evaluation | ✅ wired (in-process) |
| [**Atreides**](https://github.com/paarthbhatt/Atreides) | MCP / tool authorization (proof-carrying receipts) | 🔜 reviewed, deferred |
| [**Agentyc**](https://github.com/paarthbhatt/Agentyc) | Runtime observability / incident replay | 🔜 reviewed, deferred |

## Repositories

| Repo | Role |
|------|------|
| [`epimetheus-red-platform`](https://github.com/paarthbhatt/epimetheus-red-platform) | Orchestration layer — unified schema, adapters, campaign runner, graph, REST API, dashboard |
| [`epimetheus-red-demo-target`](https://github.com/paarthbhatt/epimetheus-red-demo-target) | SupportBot — deliberately-vulnerable demo target |
| [`Guardiant`](https://github.com/paarthbhatt/Guardiant) / [`entropy-firewall`](https://github.com/paarthbhatt/entropy-firewall) / [`leviathan`](https://github.com/paarthbhatt/leviathan) / [`Atreides`](https://github.com/paarthbhatt/Atreides) / [`Agentyc`](https://github.com/paarthbhatt/Agentyc) | The five engines |
| [`epimetheus-core`](https://github.com/paarthbhatt/epimetheus-core) | Shared scanner core (regex + AST + LLM secret detection) |
| [`agent-incident-tracker`](https://github.com/paarthbhatt/agent-incident-tracker) | Public registry of AI-agent security incidents |

## Documentation

- `docs/VISION.md` — the product vision (positioning, engines, dashboard, GTM, pricing).
- `docs/MERGE-PLAN.md` — how the five engines merge into one platform.
- `docs/PHASE-1-PLAN.md` — the build sequence.
- `docs/engines/*.md` — deep technical reviews of each engine (output contracts, integration seams).

## License

MIT
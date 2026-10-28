> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red — Merge Architecture & Phase 1 Implementation Plan

**One-liner:** Continuous security testing platform for AI applications and
autonomous agents. "GitHub Actions for attacking your AI before attackers do."

**Principle:** Reuse the five engines, build a thin orchestration layer.
Do NOT merge codebases or reim...</think>

<｜DSML｜tool_calls>
<｜DSML｜invoke name="write_file">
<｜DSML｜parameter name="content" string="true"># Epimetheus Red — Merge Architecture & Phase 1 Implementation Plan

**One-liner:** Continuous security testing platform for AI applications and
autonomous agents. "GitHub Actions for attacking your AI before attackers do."

**Principle:** Reuse the five engines, build a thin orchestration layer.
Do NOT merge codebases or reimplement engines.

**Integration substrate:** Python 3.11 FastAPI orchestrator. Three engines
import in-process (entropy, leviathan, agentyc). Two are reached out-of-process
(Guardiant via `CLI -f json` subprocess; Atreides via its HTTP gateway).

---

## 0. Repo layout

```
epimetheus-red/
├── engines/                  # cloned, unmodified (except leviathan asyncio fix)
│   ├── Guardiant/            # TS — code scan, Finding[] / SARIF
│   ├── entropy-firewall/     # Py — prompt-injection, EntropyVerdict
│   ├── Atreides/             # TS — MCP authz, signed hash-chained Receipt
│   ├── Agentyc/              # Py — runtime, EnforcementDecision + attestation
│   └── leviathan/            # Py — adversarial, coverage matrix + verdict
│   └── _reviews/             # 5 deep reviews (output contracts)
├── platform/                 # NEW — the orchestration layer (this repo's product)
│   ├── app/
│   │   ├── main.py           # FastAPI app factory
│   │   ├── schema/           # unified findings + evidence schema (pydantic)
│   │   ├── adapters/         # one adapter module per engine
│   │   │   ├── guardiant.py
│   │   │   ├── entropy.py
│   │   │   ├── leviathan.py
│   │   │   ├── atreides.py
│   │   │   └── agentyc.py
│   │   ├── graph/            # security graph (in-memory + sqlite for v1)
│   │   ├── discovery/        # asset discovery
│   │   ├── campaign/         # baseline + attack campaign runner
│   │   ├── regression/       # re-run / delta
│   │   └── routes/           # dashboard API + reproduce/fix/retest
│   ├── tests/                # adapter + schema + campaign tests
│   └── pyproject.toml
└── VISION.md, PHASE-1-PLAN.md, <this file>
```

---

## 1. Unified findings schema (MILESTONE 1 — everything depends on it)

One envelope every adapter emits into. Pydantic v2 model, minimal v1:

```python
class Severity(str, Enum):
    critical, high, medium, low, info

class Finding(BaseModel):
    finding_id: str            # platform-assigned, stable
    engine: Literal["guardiant","entropy","leviathan","atreides","agentyc"]
    engine_finding_id: str     # native id the engine gave it
    severity: Severity
    title: str
    description: str
    affected: list[str]        # component / endpoint / agent / tool / file:line
    evidence: dict             # reproduction, receipt, replay ref, scan ref
    context: dict              # agent, model, prompt, tool call, policy, deployment
    status: Literal["open","reproduced","fixed","rejected","false_positive"]
    first_seen: datetime
    last_seen: datetime
```

Evidence envelope (for Atreides receipts + Agentyc replay):
```python
class Evidence(BaseModel):
    evidence_id: str
    kind: Literal["reproduction","receipt","replay","scan_output","verdict"]
    engine: str
    hash: str                  # tamper-evidence — Atreides/Agentyc already hash-chain
    payload: dict              # the native record
    verified: bool
```

**Do NOT unify engine internals.** Unify only what the platform must
display, triage, and retest.

---

## 2. Engine adapters (MILESTONES 2-6, ordered)

Each adapter = `invoke engine headlessly → map native output → list[Finding]`.
Each adapter output was documented in `_reviews/`. Adapter order (easiest first):

| # | Adapter | Native contract → maps to |
|---|---------|---------------------------|
| 2 | guardiant.py | `Finding[]` / `-f json` → Finding (severity map, cvss→severity, evidence=file:line) |
| 3 | entropy.py | `EntropyVerdict` + `ThreatInfo[]` → Finding (threat_level→severity) |
| 4 | leviathan.py | `coverage.matrix[].triggered` + `measurements[].verdict` + `hardening_delta` → Finding (red-team + remediation) |
| 5 | atreides.py | signed `Receipt` (decision/policy/reason + hash chain) → Finding/Evidence (verify sig first) |
| 6 | agentyc.py | `EnforcementDecision` + `AttestationRecord` + `TelemetryEvent` → Finding/Evidence (replay) |

Atreides + Agentyc come **after** the Guardiant+Entropy+Leviathan core flow
proves end-to-end (they need a live agent to be meaningful).

---

## 3. Security graph (MILESTONE 7)

v1 = structured relationship store (sqlite), no graph DB. Answers:

```
Finding → Component/Agent/Tool/Endpoint → Permission/Policy/Data → Business
impact → Attack path → Evidence
```

Enough to answer "what can this agent reach, and what fails along the way."

---

## 4. Asset discovery + campaign runner (MILESTONE 8)

- discovery: from GitHub repo (AI components, tools, MCP servers, endpoints)
  + a connected AI endpoint (model, tools, permissions).
- campaign: run Guardiant scan + Entropy eval + Leviathan campaign against
  the target, collecting unified findings into the graph.

---

## 5. Dashboard v1 + Reproduce/Fix/Retest (MILESTONE 9)

Six sections per vision, ship three first:
- **Overview** (posture, last test, buttons)
- **Findings** (GitHub-Issues-like, Reproduce → Fix → Retest)
- **Attack Lab** (campaign view, blocked/successful, novel behaviors)

Reproduce (show the attack/decision/incident) → Fix (recommended policy/patch)
→ Retest (re-run, finding must move). This loop is the product.

---

## 6. Regression hook (MILESTONE 10)

Change (model, prompt, MCP, permission, PR merge) → trigger re-run → emit
regression report (before/after delta). v1 does not block deploys; it produces
the report.

---

## 7. Deferred (explicitly out of v1)

- Trust Center (enterprise evidence surface) — after a paying design partner.
- Billing/onboarding hardening — after three people pay.
- Full Atreides/Agentyc live-agent integration — after core flow proves out.

---

## Phase 1 done = ?

- A connected customer (or design partner) connects GitHub + an AI endpoint and
  gets a unified finding back through the dashboard.
- At least one finding goes through Reproduce → Fix → Retest, verifiably resolved.
- One unified findings format, regardless of engine.
- A regression re-run triggered by a change, producing a report.

---

## Risks (from reviews + vision)

1. Five engines at once → sequence adapters, prove pattern on one first.
2. Score-before-evidence → the number is not the product; the evidence is.
3. Atreides/Agentyc too early → needs a live agent; don't block v1 on it.
4. Schema over-engineering → v1 schema only carries display/triage/retest.
5. Trust Center too early → enterprise-sales asset, not MVP.
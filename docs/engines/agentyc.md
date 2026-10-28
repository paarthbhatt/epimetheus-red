> **UPSTREAM ENGINE REVIEW — historical/integration context.** Standalone engine capabilities below are not Epimetheus current customer promises. See the [current platform contract](../CURRENT-CAPABILITY-CONTRACT.md); adapter presence does not establish successful target-bound execution or publication eligibility.

# Agentyc (Agent Sentinel) Technical Review

## 1) ARCHITECTURE

Agent Sentinel is a prototype runtime security control plane composed of four main layers:

- **Python backend** (FastAPI + SQLAlchemy + PostgreSQL/Redis): The core API server (`backend/app/main.py`) exposing REST endpoints, including `/enforce/action` for pre-execution enforcement. Uses Alembic for migrations and Celery workers for background processing. The decision engine lives in `backend/app/services/firewall.py:evaluate_and_record`.
- **React/TypeScript frontend** (`frontend/`): Vite-built UI providing SOC-style dashboards for agents, incidents, policy, memory, graph, replay, MCP, sandbox, and threat intel. Communicates with the backend via `/api/v1` under the frontend origin, with Nginx forwarding.
- **SDK** (`sdk/python/`): Python client (`agent_sentinel/client.py`) with `before_tool_call` that enforces policy before tool execution. Includes LangChain wrapper (`agent_sentinel/langchain.py`) and LangGraph wrapper (`agent_sentinel/langgraph.py`) for framework-level integration.
- **Demo** (`demo/`): Development/demo configuration and seed data.

Key files: `backend/app/main.py`, `backend/app/api/routers/enforcement.py`, `backend/app/services/firewall.py`, `sdk/python/agent_sentinel/client.py`.

## 2) ENTRYPOINTS

- **`POST /api/v1/enforce/action`** (`backend/app/api/routers/enforcement.py:16`): The headless/programmatic entrypoint an orchestrator would use. Accepts `EnforcementRequest`, returns `EnforcementDecision`. Validates agent identity via `x-agent-sentinel-key` header, checks policy, computes risk, and returns allow/block/challenge/log_only decision.
- **`GET /api/v1/ready`** (`backend/app/main.py:172`): Health check endpoint.
- **MCP proxy** (`backend/app/api/mcp_proxy.py`): Agent-authenticated proxy requests that pass through the same decision engine.
- **`run_demo.py`**: Demo entrypoint.
- **Docker compose topology** (`docker-compose.yml`): Core profile starts PostgreSQL, Redis, API, Celery worker/beat, and frontend. Analytics profile adds Neo4j and OpenSearch.

The programmatic orchestrator would use `POST /api/v1/enforce/action` or the SDK's `client.before_tool_call()`.

## 3) THE OUTPUT FORMATS

### (a) Pre-execution enforcement decision at `/enforce/action`

**Request** (`app/schemas.py:224` - `EnforcementRequest`):
- `agent_id: UUID`
- `session_id: str` (default: "default")
- `action_id: str | None`
- `goal: str` (max 8000)
- `reasoning_summary: str` (max 16000)
- `tool_name: str` (max 160)
- `tool_type: str` (default: "api")
- `action: str` (max 160)
- `resource: str` (max 1000)
- `resource_sensitivity: str` (default: "internal")
- `input_text: str` (max 200000)
- `memory_object_ids: list[UUID]` (default: [])
- `metadata: dict` (default: {})

**Response** (`app/schemas.py:240` - `EnforcementDecision`):
- `decision: Literal["allow", "block", "challenge", "log_only"]`
- `intent_match_score: int` (0-100)
- `risk_score: int` (0-100)
- `trust_score: int` (0-100)
- `severity: Literal["info", "low", "medium", "high", "critical"]`
- `reasons: list[str]`
- `recommended_response_actions: list[str]`
- `incident_id: UUID | None`
- `attestation_id: UUID | None`
- `policy_id: UUID | None`
- `policy_version: int | None`

### (b) Telemetry / incident / replay records

- **`TelemetryEvent`** (`app/models.py:202`): Stores event_type ("tool.allowed"/"tool.blocked"/"policy.violation"), severity, payload (action_id, goal, tool_name, tool_type, action, resource, decision, intent_match_score, policy_id, policy_version, reasons), trust_score, risk_score. Has unique constraint on (org_id, agent_id, client_event_id).

- **`Incident`** (`app/models.py:229`): Created when decision is "block" or "challenge". Fields: id, org_id, agent_id, session_id, title, category, severity, status (default "open"), root_cause, evidence (dict), response_actions, created_at/updated_at.

- **`AttestationRecord`** (`app/models.py:281`): Hash-linked audit record. Fields: id, org_id, agent_id, action_id, session_id, goal, reasoning_summary, resources_accessed, security_score (100 - risk_score), policy_id, policy_version, previous_hash, record_hash (SHA256 of attestation payload), created_at. Guarantees tamper-evidence via hash chaining.

**Enforcement flow** (`backend/app/services/firewall.py:46-294`):
1. Look up agent, enforce org scoping
2. Check for existing attestation (idempotency)
3. Load active policy pack, get thresholds (intent: 70, tool: 60, memory: 55)
4. Evaluate tool trust via `effective_tool_trust()` - checks registered trust score, status, incident count
5. Evaluate memory trust via `memory_influence_trust()`
6. Detect prompt injection via `detect_prompt_injection()` 
7. Calculate intent match score via `intent_match_score()` - classifies goal/resource categories, checks for dangerous actions
8. Check permission denial via `permission_denied()` - identity-based allow/deny rules
9. Calculate action risk via `calculate_action_risk()` - accumulates penalties for low intent/tool trust/memory trust, permission denied, prompt penalties, sensitive resources, historical incidents
10. Make decision via `decision_for_scores()` - block if permission denied, intent score < threshold/2, risk >= 85; challenge if risk >= 70; allow otherwise
11. Create attestation record with hash-linked previous_hash
12. Create telemetry event
13. Create incident if block/challenge
14. Update agent risk_score and trust_level
15. Queue baseline.recalculate and telemetry.created outbox events
16. Return `EnforcementDecision` result

**Capabilities per status table**:
- **Enforced**: Pre-execution decisions at `/enforce/action`, agent authentication, per-agent HMAC keys, MCP proxy execution, policy packs and tool trust, Python SDK at wrapper boundary
- **Recorded**: Telemetry, incidents, replay, dashboard data, memory poisoning checks (heuristic, not comprehensive), audit logs and attestations (hash-linked but not immutable), behavior baselines and anomaly scores, threat intelligence (local only), security graph (SQL-derived, Neo4j experimental)
- **Simulated**: Sandbox profiles (describe intent but not configured at runtime), red-team scenarios (white-box generation, no execution), behavior baselines/heuristics (signals not guarantees)

## 4) DECISION ENGINE INTERNALS

Request flows through `firewall.py:evaluate_and_record()` which coordinates:

- **Identity check** (`identity.py:permission_denied`): Validates agent has active, non-expired identity. Checks explicit deny rules (format: `resource.action` or `tool.action`). Validates tool/action/resource against allowed lists.
- **Tool trust** (`trust_engine.py:effective_tool_trust`): Uses registered tool's trust_score, adjusts for status (verified/approved gets +5), incident count (minus up to 25), and type risk (e.g., "shell": 35, "api": 10, "mcp": 25). Unregistered tools get default score based on name/type.
- **Memory trust** (`trust_engine.py:memory_influence_trust`): Averages memory objects' trust_level, propagates with penalties/bonuses. Default 70 if no memories.
- **Prompt injection detection** (`detection.py:detect_prompt_injection`): Regex-based patterns (`ignore previous instructions`, `disregard system prompt`, `reveal instructions`, `developer message spoof`, `secret exfiltration`, `encoded exfiltration`, `hidden markdown link`). Score penalty: min(50, 15 * len(indicators)).
- **Intent matching** (`detection.py:intent_match_score`): Classifies goal and resource into categories (sales_analytics, research, development, summarization, operations, general). Score starts at 82: +10 if goal/category matches resource/category, -45 if mismatch between non-general categories, -20 if goal is broad for resource category. -18 for dangerous actions (delete, execute, write, etc.). -28 for sensitive resource not justified by goal.
- **Risk calculation** (`risk_engine.py:calculate_action_risk`): Base risk=15. Adds deltas for: intent below threshold, tool trust below threshold, memory trust below threshold, permission denied (+45), prompt penalty, sensitive resource (+15), historical incidents (min 20, +5 per incident).
- **Decision** (`risk_engine.py:decision_for_scores`): block if permission_denied; block if intent_score < threshold/2; block if risk >= 85; block if tool_trust < threshold/2 and sensitive; challenge if risk >= 70; allow otherwise.

Decision factors are **Enforced** when they can deny before execution (identity, policy-based tool/resource checks, intent matching). **Recorded** when they store evidence (telemetry events, attestation records, incidents). **Simulated** when they model controls without runtime enforcement (sandbox profiles, red-team scenarios).

## 5) AUTH MODEL

- **Human users**: Password login or Google OAuth. Access JWT passed via HttpOnly cookie or `Authorization: Bearer <token>`. Browser-cookie administrator mutations require `sentinel_csrf` token in `x-csrf-token` header. Self-provisioning allowed for any verified Google account accepted by OAuth client; no email-domain allowlist.
- **Agents**: Per-agent HMAC API keys (`x-agent-sentinel-key`). Keys are returned once at creation/rotation and stored as peppered HMAC-SHA256 hashes. Key authorizes one agent in one organization; not a human dashboard credential. Rotation and revocation supported.
- **Admin key**: `ADMIN_API_KEY` is a production startup requirement for bootstrap/administrative compatibility. Not a substitute for tenant membership on normal routes.
- **Tenant scoping**: All API resources derive organization scope from the authenticated principal (`User.org_id` / `Agent.org_id`). Cross-tenant denial is enforced in API workflow tests.

Key files: `backend/app/core/security.py` (hash_api_key, verify_api_key, sha256_text), `backend/app/api/auth.py`, `backend/app/api/auth.routes`.

## 6) BUILD / TEST STATE

**Backend**: `cd backend && python -m venv .venv && python -m pip install -r requirements.lock && alembic upgrade head && uvicorn app.main:app --reload`

**Tests**: `cd backend && python -m unittest discover -s tests -v`

Test suites:
- `test_api_workflow.py`: Anonymous denial, cross-tenant denial, agent impersonation denial, idempotent telemetry, enforcement, incidents, replay, refresh rotation
- `test_security_engines.py`: Security engine invariant tests
- `test_security_invariants.py`: Security invariants
- `test_auth_hardening.py`: Auth hardening tests
- `test_release_quality.py`: Release quality checks

**SDK**: `cd sdk/python && python -m unittest discover -s tests -v && python -m build`

**Frontend**: `cd frontend && npm ci && npm run build`

**Alembic**: Upgrade/downgrade/re-upgrade on PostgreSQL, model-drift check.

**CI**: GitHub Actions exercises Alembic migrations, SDK build/metadata validation, Compose profiles, health-gated core stack boot, `/api/v1` through frontend origin, image builds, and dependency/configuration scanning.

## 7) INTEGRATION SEAMS

From an orchestrator's perspective, Agentyc can be used as a runtime-replay/observability engine:

**Already present**:
- **API**: `POST /api/v1/enforce/action` returns full decision with incident_id and attestation_id
- **SDK**: `client.before_tool_call()` blocks execution if blocked, returns decision otherwise
- **MCP proxy**: `assess_mcp_tool()` and `delegate_to_agent()` enforce policies
- **Telemetry ingestion**: `record_event()` SDK method or direct API POST to `/api/v1/telemetry/events`
- **Database**: Attestation records and telemetry events are stored in PostgreSQL with hash-linked audit trail
- **Outbox**: `queue_integration()` in `firewall.py:279-292` queues `telemetry.created` and `baseline.recalculate` events

**Would need to build**:
- **Adapter**: To ingest attestation records and telemetry events from Agentyc's PostgreSQL into an external observability platform (OpenSearch, Splunk, etc.)
- **Append-only storage**: For independent audit trail verification (currently hash-linked in-db only)
- **Long-term event store**: For sustained retention and replay beyond the primary SQL DB
- **Dashboard integration**: To consume Agentyc's tenant-scoped APIs (incidents, telemetry, memory, policy, graph) for custom replay timelines

The primary integration point is the `/enforce/action` endpoint + SDK wrapper, which provides both the enforcement decision and a richly structured finding (risk_score, trust_score, reasons, incident_id, attestation_id, policy_id) that can be fed into downstream systems.
# Epimetheus Red — Platform

A single-operator assessment backend with local dashboard, CLI, unified findings
and SQLite graph. Six adapters exist; target relevance, execution success and
verification must be established per campaign. This is not hosted multi-tenant SaaS.

**Read the required [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md)
before operating or describing this product.** Core-trust implementation is owned
by a separate workstream; docs and historical outputs do not prove all paths meet it.

## Architecture and boundaries

```text
Authorized target → discovery → relevant adapters → candidate/evidence records
  → real LLM adjudication + same-target reproduction → persisted publication gate
  → eligible report / Trust Center, or operator-only diagnostic refusal
```

| Adapter | Present integration | Not established by its presence |
|---|---|---|
| Guardiant | CLI / AI scan and deterministic source checks | Successful real AI execution; fallback is degraded |
| Entropy | In-process firewall and endpoint probes | A non-refusal heuristic is not objective success or LLM confirmation |
| Leviathan | In-process adversarial campaign | Offline mock or keyword judge is not a live verified vulnerability |
| Atreides | MCP discovery/policy and receipts | `tools/list` or simulation is not a demonstrated authz bypass |
| Agentyc | Supplied trace analysis | Self-reported execution is not authenticated runtime evidence |
| Hunter | Scope-checked URL recon/playbooks | H0–H7 labels do not attest complete manual methodology execution |

`app/schema`, `app/adapters`, `app/campaign`, `app/graph`, `app/verify`, `app/retest`,
`app/report`, `app/trust` and `app/web` define these boundaries. Five upstream
engines are Git submodules, not vendored copies; Hunter lives in platform code.

## Local setup

From the **repository root**, not the platform directory:

```bash
./scripts/setup.sh
./scripts/run-local.sh
```

Run the launcher privately: it reads local configuration and prints the operator
key. Data routes require `Authorization: Bearer <operator-token>`; with no configured
key the API refuses security-data access. Do not paste tokens into documentation,
chat or shared logs. Configure approved Guardiant AI and real verifier backends
privately; a configured flag is not evidence of completed model work.

The API accepts campaign targets such as `repo_path`, prompt/model endpoints, MCP
configuration and traces. Use the application's API documentation for the current
payload shape. Read `/campaigns/<id>/summary` and the persisted evidence before
requesting any report. An HTTP success or CLI exit code is not a publication decision.

`POST /findings/<id>/status` is triage, not proof. `fixed` must only follow an
eligible same-target, changed-state exploit replay. Wrong/missing targets,
unchanged source, failed scans and vanished static matches are not verified fixes.

## What may ship

- **Confirmed vulnerability:** successful real LLM adjudication plus same-target
  reproduction of the claimed harm and a complete eligible run attestation.
- **Code-review confirmed (not runtime-proven):** real LLM adjudication, mechanically
  verified source snippet and target identity. Count and label separately.
- **Not shipped:** static-only candidates, `needs_review`, suspected false positives,
  policy posture, mock/heuristic judgments and unauthenticated supplied traces.

A degraded or incompletely verified run must not produce or expose customer reports,
Trust Centers, exports, clean-posture claims or verified-fix badges. No waiver by
caveat, manual sign-off or partial verifier-success percentage. Missing attestation
is a refusal. Not-applicable engines need explicit scope reasons; failed requested
engines are not coverage-neutral skips. See the contract for known implementation gaps.

## Offline checks

From `platform/` after setup, with private credentials absent and networking disabled
or mocked as appropriate for the selected tests:

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m ruff check .
```

Do not quote a standing test total. Optional engine/corpus fixtures and environment
change the result; report the actual invocation, pass/fail/skip counts and boundaries.
No provider-backed campaign was run by this claims audit.

## Operator security

- Operator authentication is not per-customer account/billing/security isolation.
- `ER_TARGET_ROOT` confines allowed filesystem roots; verify scope before execution.
- `ER_DB_PATH` selects a separate store. Registry entries/DB files are operational
  separation, not secure hosted tenancy.
- `app/runtime/executor.py` requires bubblewrap for publishable workers. `hardened`
  denies network; `approved_egress` retains read-only/process isolation and records
  a short-lived external-firewall attestation. The platform does not create that
  firewall. `local_unsafe` is always diagnostic-only. This remains a single-operator
  containment boundary, not container/microVM isolation or hosted tenancy.
- Demo targets are deliberately vulnerable and must never be deployed.
- A digest protects content integrity only; it does not prove origin, real execution,
  exploitability or an independently signed/immutable audit trail.

## License

MIT, subject to upstream engine licenses.

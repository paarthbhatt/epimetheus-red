# Epimetheus Red — Operations Runbook

Who this is for: whoever runs a campaign, ships a report, or gets paged when
something degrades. Read Section 1 before every run; static-only runs are not
product output.

## 1. Environment setup

AI mode is a hard requirement for `--repo` scans. The lifecycle CLI fails fast
(`AIModePolicyError`) if `GUARDIANT_ENABLE_AI=1` is not present — a static-only
Guardiant run is a degraded fallback, **not product output**, and must never be
shipped as a report (see Section 6).

```bash
# --- LLM verifier backend (hcnsec, OpenAI-compatible /chat/completions) ---
export HCNSEC_BASE_URL="https://api.hcnsec.cn/v1"   # POST {base}/chat/completions
export HCNSEC_API_KEY="<bearer token>"
export HCNSEC_MODEL="glm-5.3-flash"   # default if unset (auto-selected fallback model)

# --- Guardiant AI mode (the code-context agent scan) ---
export GUARDIANT_ENABLE_AI=1
export GUARDIANT_AI_PROVIDER=openai
export OPENAI_BASE_URL="$HCNSEC_BASE_URL"  # same endpoint is fine
export OPENAI_API_KEY="$HCNSEC_API_KEY"
export OPENAI_MODEL="$HCNSEC_MODEL"        # or GUARDIANT_AI_MODEL overrides
```

Notes:
- Model resolution: if no explicit model is set, the backend auto-selects, with
  `glm-5.3-flash` as the default/fallback model id
  (`platform/app/verify/llm_verifier.py`, `HCNSEC_MODEL_DEFAULT`).
- Verifier calls: 90 s timeout, 2 retries after the first attempt (3 total).
- `GUARDIANT_AI_MODEL` overrides the model for Guardiant independently of
  `OPENAI_MODEL` when the two should differ.
- Never commit keys. The adapter only forwards allowlisted env vars
  (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `ANTHROPIC_API_KEY`)
  into the engine subprocess.

## 2. Running a campaign

The interface below is implemented in `platform/app/lifecycle_cli.py`
(contract owned by the lifecycle workstream — check `--help` after any pull):

```bash
cd platform
python -m app.lifecycle_cli                              \
    --repo /path/to/target-repo                          \  # read access, code scan
    [--url https://staging.example.com/mcp]              \  # HTTP MCP endpoint (/mcp or /sse)
    [--mcp-cmd 'node dist/index.js /allowed']            \  # stdio MCP/agent command
    [--trace agent-run.jsonl]                            \  # agent trace-agentyc replay
    [--db-path data/epimetheus.db]                       \  # SQLite graph store
    [--out-dir reports/lifecycle]                           # artifacts
```

Contract: runs Discover → Attack → Verify → Fix → Retest → Prove → Watch,
prints a stage summary table, and writes artifacts (bundle JSON, graph DB,
report drafts) under `--out-dir`. Exit non-zero on `AIModePolicyError`.
The bundle's `degraded` / `degraded_reasons` fields are the ship/no-ship
signal — see Section 6before anything leaves the building.

## 3. Engine routing table

Which engines run is determined by the inputs you supply (automatic — see
`platform/app/lifecycle.py` routing):

| Input provided | Engines that run | Notes |
|---|---|---|
| `--repo PATH` | **guardiant** (AI-agent code scan) + entropy/leviathan if a surface is also given | Guardiant requires repo read access; without AI env it degrades to `static_fallback` — see Section 6. |
| `--mcp-cmd '…'` (stdio) | **atreides** (live tools/list observation, hash-chained receipts) + entropy (probes stdio surface) + leviathan (probes stdio agent) | Atreides findings are `target_verified`. |
| `--url …` (HTTP/SSE endpoint) | **atreides** (MCP-over-HTTP surface) + **entropy** web scan (probes sent and graded) + **leviathan** (model/live endpoint objective) | Only hit endpoints you are authorized to test. |
| `--trace FILE` | **agentyc** (runtime trace replay/attestation) | Any JSON/JSONL agent trace. |
| nothing above | nothing runs | The CLI prints skip reasons per engine. |

## 4. Retest

Retest is a second lifecycle run against the patched surface; the bundle
diffs evidence per finding (`hardening_delta`, status transitions).

```bash
# after the client ships fixes, same inputs, fresh output dir:
python -m app.lifecycle_cli --repo /path/to/patched-repo \
    --url https://staging.example.com/mcp \
    --out-dir reports/lifecycle-retest-$(date +%F)
```

Confirm remediation by comparing confirmed findings from the original bundle
against the retest bundle. A finding is "fixed" only when the retest engine
does not re-fire at the same file:line/target AND the evidence diff is on
record. Report both runs side by side; never overwrite the original bundle.

## 5. Watch

Watch is scheduled re-execution of the same command on a cadence (cron/systemd
timer). Practice:

- Pin `--db-path` so findings accumulate in one graph and drift shows as new/
  changed nodes rather than a fresh campaign.
- Alert when a watch run produces any new `confirmed` finding or when a run
  ends `degraded` (a silent engine failure looks identical to "nothing found").
- Watch detects surface drift, not novel exploits — scope it honestly in SLAs.

## 6. Incident escalation and degraded runs

**needs_review queue.** Every finding with a sub-0.90 verdict, an `unclear`
verdict, or a verifier error lands in `needs_review`. Owner: the campaign
operator (the person who ran the scan) triages within 2 business days; if the
operator is unavailable, the report ships with the queue clearly marked
"pending human review" — never silently dropped. Triage decisions are recorded
back onto the finding with reviewer identity.

**degraded=True — the hard rule: never ship a degraded report.**
The bundle is flagged `degraded` when any engine reports degraded status —
most commonly `guardiant_mode: fallback_after_cli_error` /
`static_fallback` (AI scan crashed, static heuristics substituted), a mass
verifier-backend outage, or engine skips that contradict the requested scope.

Handling:
1. Stop. A degraded bundle is diagnostic output, not product output. The
   Oct-2026 recall sweep (10/31, ~32%) is the standing evidence for what
   static-fallback costs.
2. Read `degraded_reasons[]` in the bundle — it names the engine and reason.
3. Fix the cause (LLM env keys, endpoint reachability, engine CLI error),
   re-run the full lifecycle, and confirm `degraded: false` before drafting
   any client report.
4. Blocked > 4 hours? Escalate to the platform owner with the bundle path and
   reasons attached; notify the client contact that the campaign slipped —
   a late report is honest, a degraded report is not.

**Verifier backend outage.** hcnsec errors do not fail the scan; affected
findings go to `needs_review` by design. If >20% of a campaign's verdicts are
errors, treat the campaign as degraded (step 6.3) rather than shipping a
report where most findings are unverified.

## 7. Quick self-check before any ship

- [ ] `degraded: false` in the bundle
- [ ] guardiant ran in AI mode (mode ≠ `static_fallback`)
- [ ] verifier backend = `hcnsec`, error count sane, no mass-unclear
- [ ] no `suspected_fp` findings in the client-facing report
- [ ] every `confirmed` finding traces to hash-verified evidence
- [ ] retest (if remediation was claimed) run from the same input contract

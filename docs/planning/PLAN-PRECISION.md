> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# PLAN-PRECISION — Turning Findings Into Verified Truth

Date: 2026-10-12 (evening). Owner: Alfred. Status: ACTIVE.
Baseline evidence: `external-validation/results/` (campaign f8e19f3).

## Diagnosis (measured, not guessed)

| Layer | Result on 9-target campaign | Verdict |
|---|---|---|
| Guardiant fallback regex | 155 findings on autogen: 0 real (212/213 verified FP) | Root cause of FP flood. No dataflow; fires on placeholders, tests, by-design patterns |
| Guardiant CLI (TS engine) | ~0 python-relevant findings (87-line python-parser) | TS-centric; python coverage too thin to matter yet |
| Atreides (MCP authz) | 41/41 target-verified, hash-chained | WORKS. Only gap: stdio-vs-HTTP severity calibration |
| Entropy / Leviathan / Agentyc | 1-2 findings each | Specialized; fine, but starved of inputs (no live models/traces) |
| Verification harness (omnirush) | 212+36 verified, 0.93 mean conf, reasoning grounded | The asset. Promote from script to product layer |

Reframe: autogen/langgraph are probably *clean* for these bug classes — 0 TP there
is not failure. 217 FP is. The open question is RECALL on genuinely vulnerable
targets, which we cannot measure until we have a known-truth suite.

## North-star metrics (fixed eval, no moving goalposts)

1. Recall ≥ 80% on known-truth vulnerable suite (Phase 1a manifest)
2. Verified precision ≥ 80% on clean suite (autogen, langgraph, official mcp-servers)
3. Planted-vuln suite stays 100% (`tests/test_guardiant_accuracy.py`)
4. No finding ships `critical/confirmed` without a verifier pass (when verify on)

## Phases

### Phase 1 — Ground truth + routing (tonight)
- 1a **[Subagent A] Known-truth target suite.** Curate ≥5 public, deliberately
  vulnerable OSS repos (insecure MCP servers, vulnerable LLM/agent apps, OWASP
  LLM Top-10 demo apps). Clone under `external-validation/eval-suite/targets/`.
  Deliverable: `eval-suite/manifest.json` — per target: repo URL, commit SHA,
  seeded bug classes with file:line citations from the repo's own docs. Rule:
  public OSS, clone+static+local-run only, no hosted traffic.
- 1b **[Alfred] Engine router.** `app/campaign/router.py`: classify target
  (languages, framework, mcp-present, tests-ratio) → route engines + set
  expectations. Fallback runs everywhere but its findings enter verification
  with low prior.
- 1c **[Subagent B] Verification layer as product.** `app/verify/llm_verifier.py`
  + tests, from `burst_verify.py`/`postfix_verify3.py` patterns. Verdicts
  persisted on findings (evidence + context, minimal schema churn). Runner
  integration behind `--verify` flag. Findings: confirmed / needs_review /
  suspected_fp. Must keep 129 tests green + new tests.

### Phase 2 — The engineering core (next 1-2 days)
- 2a **[Subagent C] Python taint engine.** `app/adapters/taint_py.py`:
  interprocedural (function-summary) taint for Python — sources (web handlers,
  argv, env), sinks (open/exec/subprocess/pickle/yaml.load/cursor.execute),
  sanitizers (realpath+confine, shlex.quote, parameterization, int casts),
  propagation (assign, unpack, call-return, containers). TDD mandated:
  (i) planted fixtures must stay 100%, (ii) every corpus FP (212 recorded)
  becomes a negative test — engine must NOT fire on it, (iii) target: ≥95%
  of corpus negatives suppressed vs current fallback. Replaces fallback for
  `.py`; fallback keeps non-python files. Report standalone counts on
  autogen/langgraph clones.
- 2b **[Alfred, after B+C land] Integration:** runner routes .py through taint
  engine, all findings through verifier; per-detector precision stats persisted.
- 2c **[Alfred] Atreides severity calibration:** transport-aware severity
  (stdio=context not exposure; HTTP unauth=critical stands).

### Phase 3 — The proof (after fresh omnirush pool, 00:00 UTC reset)
- Full pipeline on BOTH suites (clean + known-truth).
- Omnirush verification burst on every finding (fresh 42.5M).
- `external-validation/EVAL-REPORT.md`: per-engine, per-detector precision/recall
  vs today's baseline (283 findings, ~0 verified TP, fallback precision 0%).
- Commit + report card to Parth.

## Delegation map

| Work | Owner | Tokens |
|---|---|---|
| Plan, router, integration, final report | Alfred (me) | 0 (local) |
| Known-truth suite | Subagent A | 0 (git+local) |
| Verify layer | Subagent B | 0 (codegen) |
| Python taint engine | Subagent C | 0 (codegen) |
| Verification bursts (accuracy oracle) | omnirush (gpt-6-astra) | ~1-2M of fresh pool |

## Omnirush operational rules (hard-won, non-negotiable)

- All omnirush calls: `cwd=~/omnirush-burst`, `-c -p`, timeout ≥660s (seat wait
  is up to 10 min), extract LAST JSON object with "verdict" key.
- Stale-process hygiene: kill only ppid==1 AND age>20min AND version-dir 2.4.4.
  NEVER touch the 2.3.10 chain (user's live CLI session) or a running burst.
- The 42.5M pool is SHARED with Parth's session. Check `usage --json` before
  large batches; throttle if >80%.
- Capacity errors ("no seat came free"): backoff 90s×attempt, max 4 attempts.

## Hard rules for all workers

1. No fabricated results. Every claim carries a command output or file path.
2. Engines are verified by running, not by reading.
3. Public OSS only; clone/static/local-run; no hosted-target traffic.
4. All work lands in git with the eval numbers inline.

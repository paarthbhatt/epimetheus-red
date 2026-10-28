> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# PLAN-PRECISION-2 — Closing the Recall Gap (45.5% -> target 75%+)

Date: 2026-10-14. Baseline: external-validation/results/eval/_aimode-sweep.json (15/33).
Execution: omnirush agents ONLY (Hermes stays out of the engine work). Verify gates:
full platform test suite stays green; re-run affected target(s) through the sweep harness.

## Miss taxonomy (18 missed seeds -> 4 root causes)

### R1 — Python f-string SQL (3 seeds: llm-agent x2+1 prompt-inj->sqli, DVGA x1)
`cursor.execute(f"SELECT ... WHERE userId = '{str(userId)}'")` — taint engine handles
execute() sinks but misses f-string interpolation as a taint-carrier into the SQL sink.
Also the Tool-description variant (tools.py:43) where the query text itself leaks user
input via LangChain Tool description — needs the "prompt-injection-leads-to-sqli" rule.

### R2 — JS dynamic sinks (5 seeds: vulnerable-node x4, DVWA-node n/a)
vulnerable-node misses: path.join(IMG_DIR, req.query.file) -> fs.readFile (path trav),
exec(`ping -c 2 "${host}"`) template-literal (cmd inj), pool.query(string-concat) (sqli x2).
Fallback has _scan_js but it's too shallow (eval/exec only). Need JS mini-taint: source
(req.query/req.body/req.params) -> sink (fs.*, child_process.*, pool.query/mysql/query)
with template-literal + concat propagation. Guardiant core has ast-parser.ts (TS) — check
whether it already handles these before writing new rules.

### R3 — PHP zero coverage (4 seeds: DVWA x4)
No PHP analyzer anywhere (Guardiant core: none; fallback: .php not even in the file walk).
DVWA is the classic PHP vuln app — this whole target scores 0. Minimal viable: regex+
heuristic PHP scanner in guardiant_fallback (shell_exec/eval/system + $_GET/$_REQUEST
concat, mysqli_query string-built SQL, include/require of request params, hardcoded
creds in config .inc.php). NOT a full PHP parser — a calibrated rule set, honest about it.

### R4 — Secrets detector gaps (3 seeds: dvmcp x2, DVGA x1)
`app.config['SECRET_KEY'] = 'very_vulnerable_secret_key'` — the _SECRET_NAME_RE doesn't
match subscript assignment style (config['SECRET_KEY']) and the entropy gate (>=3.0
bits/char) wrongly rejects lower-entropy-but-obviously-real dev keys like this one.
Fix: add subscript-assignment pattern; reconsider entropy threshold for KEY/SECRET/
TOKEN names with 'vulnerable'/'dev' comments nearby (or drop to 2.4 for explicit
secret-name matches). Also DVLAA level6:107 (path via regex-extracted user text ->
open()) — python taint engine needs regex-match .group() flows treated as sources.

## Also-noted (precision side, same effort)
- vulnerable-node located 2/2 seeds but verifier confirmed 0 — confidence calibration
  for JS findings needs review after R2 (fresh rules should raise verifier confidence).

## Execution order (omnirush agents, one per root cause, sequential lands)
1. R3 PHP scanner (biggest win: 0% -> meaningful on DVWA)
2. R2 JS mini-taint (vulnerable-node 5 seeds + future Node targets)
3. R1 f-string SQL in python taint engine (+ prompt-inj->sqli rule)
4. R4 secrets detector patterns + DVLAA regex-flow source
Then: re-run sweep -> publish new matrix -> regenerate sample report.

## Hard rules for every agent
- TDD: new tests first, then implementation. Suite must stay green (221 baseline).
- No new heavyweight deps (no tree-sitter/PHP-parser installs) — stdlib/re only.
- Honesty: rules are heuristics; document FP risk in the rule docstring.
- Every change must re-pass: planted fixtures (4/4), SAFE fixtures (0 findings),
  corpus negatives >=98.5% suppression, and the new-target gates.

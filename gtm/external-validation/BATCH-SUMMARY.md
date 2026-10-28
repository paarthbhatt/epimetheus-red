> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## External-Validation Portfolio — Verified Findings in Public OSS MCP Servers

Legitimate security research on **public code, local clones only**. No upstream
PRs, no issues filed on their repos, no disclosure to third parties, nothing of
theirs pushed anywhere. Every finding below was **reproduced with a runnable PoC
against a fresh clone** and captured real output (`evidence_kind = target_verified`).
Nothing here is inferred — where a target's defenses held, that is stated plainly.

### Confirmed findings

| # | Repo | Vuln | CWE | Severity | Reproduced? | Evidence |
|---|------|------|-----|----------|-------------|----------|
| 1 | GongRzhe/Office-Word-MCP-Server | Unrestricted filesystem access / path traversal across doc tools | CWE-22 / CWE-73 | HIGH | ✅ yes (PoC + retest still_vuln→fixed) | `evidence/poc-vulnerable.json`, `evidence/retest-output.txt` |
| 2 | modelcontextprotocol/servers (`fetch`) | SSRF — fetches any URL incl. loopback / metadata; robots gate bypassed on 4xx; follows redirects to internal | CWE-918 | HIGH | ✅ yes (loopback + redirect) | `servers-fetch/evidence/poc-fetch-ssrf.json` |
| 3 | executeautomation/mcp-playwright | SSRF — `playwright_get/post/put/patch/delete` fetch any URL, no allowlist/internal block | CWE-918 | HIGH | ✅ yes (GET leak + POST state-change) | `mcp-playwright/evidence/poc-pw-ssrf.json` |
| 4 | executeautomation/mcp-playwright | Path traversal / arbitrary file write in screenshot + save-as-PDF tools | CWE-22 / CWE-73 | MEDIUM | ✅ yes (escape sandbox + overwrite victim) | `mcp-playwright/evidence/poc-pw-pathtraversal.json` |

**4 verified findings across 3 distinct public MCP servers** (finding #1 is the
prior Office-Word proof; #2–#4 are this batch).

### Examined, no reproduced finding — stated honestly

| Repo | Why it was examined | Result |
|------|---------------------|--------|
| mark3labs/mcp-filesystem-server (Go) | path traversal / symlink escape candidate | **No MCP-reachable vuln reproduced.** `validatePath()` resolves symlinks (`EvalSymlinks`) and re-checks against allowed dirs on every op; allowed dirs are stored with a trailing separator (no prefix-match escape); `filepath.Walk` does not follow symlinks and re-validates each entry. Symlink escape would need a pre-planted symlink — and no tool creates one — so it is not reachable through the MCP surface. |
| bytebase/dbhub (TS) | read-only bypass / SQL exposure candidate | **No bypass reproduced.** The read-only pipeline (`sql-access-policy.ts` + `allowed-keywords.ts`) classifies per-statement, splits multi-statement input and takes the strictest class, blocks CTE-hidden DML, `SELECT … INTO`, escape-hatch functions (LOAD_FILE/pg_read_file/OPENQUERY/UTL_*), and both SQLite PRAGMA-setter forms (`= value` and `name(value)`). Backed by a dedicated accuracy test suite. Genuinely well-defended. |

Forcing a finding on either would have violated the no-fabrication rule.

### Our own engine vs. these bugs (honest signal for the roadmap)

The shipped **Guardiant fallback static scanner** flagged **0** findings on all
four batch targets (`evidence/batch-guardiant-fallback-scan.json`). Root causes,
precisely:

- Its SSRF/path/agency rules are **Python-AST only**; the JS/TS path (`_scan_js`)
  covers `eval`/`child_process`/secrets and has **no** TS rule for an
  unvalidated-URL HTTP client or an unconfined `path.join`/`path.resolve` file
  sink — so both mcp-playwright findings and the Go server are entirely
  uncovered.
- Even for Python, the SSRF rule keys on a URL field reached via **attribute
  access** (`platform/app/adapters/guardiant_fallback.py:502-521`), so the fetch
  server's plain `async def fetch_url(url, ...)` parameter is missed.

All four genuine findings came from **Epimetheus manual verification** running
alongside the engine — which is exactly the "we verify it actually reproduces"
layer that differentiates the platform. Concrete roadmap items:
1. Add TS/JS taint rules: HTTP-client call with an unvalidated URL arg (SSRF);
   `path.join`/`path.resolve` file sink fed by a tool argument (path traversal).
2. Add a Go ruleset (this batch had a Go target with zero coverage).
3. Broaden the Python SSRF source to parameter-named URL fields + redirect-following sinks.

*Batch assembled for Epimetheus Red · 2026-09-30 · local clones only, no upstream disclosure performed.*

---
## Independent reproduction (verified by operator, not agent self-report)
Re-run against FRESH clones on 2026-09-30:
- servers-fetch SSRF (EPI-EXT-FETCH-SSRF-001): REPRODUCED — loopback + redirect both reached internal metadata secret. VULNERABLE.
- mcp-playwright SSRF (EPI-EXT-PW-SSRF-001): REPRODUCED — GET leaked internal admin token, POST executed state-changing rotate-keys. VULNERABLE.
- mcp-playwright path-write (EPI-EXT-PW-PATHWRITE-001): REPRODUCED — screenshot name traversal + PDF absolute-path write + victim-file overwrite. VULNERABLE.
- Office-Word-MCP path traversal (EPI-EXT-WORDMCP-001): previously reproduced (arbitrary read+write).
All PoCs use simulated secrets against loopback servers; local clones only; nothing disclosed upstream.

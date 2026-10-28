> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## External-Target Validation — `executeautomation/mcp-playwright`

Legitimate security research on **public code, local clone only** — no upstream
PR, no issue filed, no disclosure to third parties, nothing pushed anywhere.
Two independent verified findings in this target.

### Target

| | |
|---|---|
| **Repo** | [github.com/executeautomation/mcp-playwright](https://github.com/executeautomation/mcp-playwright) |
| **Commit** | `2349c2891e7c499c8c07b7d78c7f3fb4c797a1da` (HEAD at time of assessment) |
| **License** | MIT © 2025 ExecuteAutomation — permits local analysis; no code redistributed here |
| **What it is** | A popular browser-automation MCP server (Playwright). Exposes navigation, screenshot/PDF capture, and a full HTTP client (`playwright_get`/`post`/`put`/`patch`/`delete`) to an LLM/agent. |
| **Package** | `@executeautomation/playwright-mcp-server` 1.0.12 |

---

### Finding 1 — `EPI-EXT-PW-SSRF-001` · HIGH · CWE-918

**The API request tools fetch any caller-supplied URL server-side with no
allowlist and no internal-range block.**

`GetRequestTool`/`PostRequestTool`/`PutRequestTool`/`PatchRequestTool`/`DeleteRequestTool`
each take `args.url` and pass it straight to the Playwright `APIRequestContext`
(`apiContext.get/post/...`) — `src/tools/api/requests.ts`. The only input
validation is `validateHeaders()` (checks header values are strings); the URL is
never inspected. There is no block for `127.0.0.1`, `169.254.169.254`,
RFC-1918, or `file:`/`gopher:` schemes.

Affected sinks (file:line):

- `src/tools/api/requests.ts:99` — `apiContext.get(args.url, ...)` (GET sink)
- `src/tools/api/requests.ts:144` — `apiContext.post(args.url, ...)` (state-changing sink)
- `src/tools/api/requests.ts:190` / `:236` / `:272` — PUT / PATCH / DELETE sinks

**Impact:** an agent under indirect prompt injection issues `playwright_get`
against cloud metadata or an internal admin API and returns the response to the
attacker; `playwright_post`/`delete` turn SSRF into **state-changing** internal
calls (rotate keys, delete records).

**PoC (`poc/poc_pw_ssrf.mjs`, evidence `evidence/poc-pw-ssrf.json`)** drives the
target's own compiled `GetRequestTool`/`PostRequestTool` against a loopback
"internal-only" service:

```
scenario_get   http://127.0.0.1:<p>/admin/secrets   -> "INTERNAL-ADMIN-TOKEN-7b91: db_root_password=hunter2 ..."   ssrf_reached_internal=true
scenario_post  http://127.0.0.1:<p>/admin/rotate-keys (body {"action":"delete_all"}) -> internal POST executed     ssrf_reached_internal=true
metadata       http://169.254.169.254/latest/meta-data/... -> target forwards it (no guard; only reachability stops it)
verdict        VULNERABLE
```

---

### Finding 2 — `EPI-EXT-PW-PATHWRITE-001` · MEDIUM · CWE-22 / CWE-73

**Screenshot and save-as-PDF tools write to caller-controlled paths with no
confinement — path traversal and absolute-path write escape the intended
downloads directory.**

- `ScreenshotTool` builds `filename = \`${args.name}-${ts}.png\`` and
  `outputPath = path.join(downloadsDir, filename)` with `args.name` and
  `args.downloadsDir` both caller-supplied and unvalidated —
  `src/tools/browser/screenshot.ts:42-49`. `args.name = "../oob_zone/x"`
  traverses out of `downloadsDir`.
- `SaveAsPdfTool` uses `path.resolve(args.outputPath || '.', args.filename)` —
  `src/tools/browser/output.ts:16`. An **absolute** `filename` ignores
  `outputPath` entirely; a `../` filename traverses out.

Affected sinks (file:line):

- `src/tools/browser/screenshot.ts:49` — `path.join(downloadsDir, filename)` → `page.screenshot({path})`
- `src/tools/browser/output.ts:16` — `path.resolve(args.outputPath||'.', filename)` → `page.pdf({path})`

**Impact:** an agent steered by untrusted page content writes/overwrites files
anywhere the process can (integrity / DoS — clobbering configs, dropping files
into autostart/`.ssh` dirs). Content is a PNG/PDF, which caps confidentiality
impact but not integrity.

**PoC (`poc/poc_pw_pathtraversal.mjs`, evidence `evidence/poc-pw-pathtraversal.json`)**
drives the target's own compiled `ScreenshotTool`/`SaveAsPdfTool` with a real
headless Chromium page and shows files landing **outside** the intended
downloads sandbox, including overwriting a pre-existing victim file.

Verbatim result on a fresh clone (`evidence/poc-pw-pathtraversal.json`), driven
against a real headless Chromium:

```
attack_a  name="../oob_zone/planted_by_screenshot"  -> PNG written OUTSIDE sandbox   file_written_outside_sandbox=true
attack_b  filename=<absolute path to oob_zone>       -> PDF written to absolute path  file_written_outside_sandbox=true (5728 bytes)
attack_c  filename="../oob_zone/authorized_keys"     -> pre-existing victim file OVERWRITTEN
          victim_before="ORIGINAL-CONTENT"  victim_after="%PDF-1.4 ..."  overwritten=true
verdict   VULNERABLE
```

`evidence_kind = "target_verified"` — both findings ran against the target's own
code on a fresh clone and captured real output.

---

### Our engine vs. these bugs — honest result

The shipped **Guardiant fallback static scanner** flagged **0** findings on
mcp-playwright (`../evidence/batch-guardiant-fallback-scan.json`). The fallback
scanner's SSRF/path rules are **Python-AST only**; its JavaScript/TypeScript
path (`_scan_js`) covers `eval`/`child_process`/secrets, with **no** TS rule for
SSRF or unconfined file-path sinks. Both findings came from Epimetheus manual
verification. Concrete roadmap item: **add TS/JS detection for (a) HTTP-client
calls with an unvalidated URL argument and (b) `path.join`/`path.resolve` file
sinks fed by tool arguments.**

### Reproduce

```bash
git clone https://github.com/executeautomation/mcp-playwright.git   # commit 2349c28
cd mcp-playwright && npm install && npm run build
# the PoCs import the built ./dist tools, so run them from the clone root:
cp <path>/poc/poc_pw_ssrf.mjs <path>/poc/poc_pw_pathtraversal.mjs .
node poc_pw_ssrf.mjs                        # Finding 1 (no browser needed)
# Finding 2 needs a Chromium; either `npx playwright install chromium-headless-shell`
# or point at a system build:
PW_CHROME=/usr/bin/chromium node poc_pw_pathtraversal.mjs
```

### Outreach hook

> "We pointed Epimetheus at the ExecuteAutomation Playwright MCP server. Two
> things stood out: the `playwright_get/post` tools will hit `127.0.0.1` and
> cloud-metadata with no guard (and `post`/`delete` make it state-changing), and
> the screenshot/PDF tools take an unchecked path so a poisoned page can get the
> agent to overwrite files outside the downloads folder. We have runnable PoCs
> against a clean clone. Happy to walk your team through both and the fix
> patterns — 20 minutes?"

*Assessment for Epimetheus Red · 2026-09-30 · local clone only, no upstream disclosure performed.*

> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## External-Target Validation — `modelcontextprotocol/servers` (fetch)

Second external proof point after the Office-Word path-traversal. Legitimate
security research on **public code, local clone only** — no upstream PR, no issue
filed, no disclosure to third parties, nothing pushed anywhere.

### Target

| | |
|---|---|
| **Repo** | [github.com/modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) — `src/fetch` |
| **Commit** | `f46d9578190b476b3501923ea8977d899e8db2cb` (HEAD at time of assessment) |
| **License** | MIT (fetch subtree; repo mid-transition to Apache-2.0) — permits local analysis; no code redistributed here |
| **What it is** | The **official reference** MCP `fetch` server. Exposes one tool, `fetch`, that retrieves a URL and returns it (HTML→markdown) to the LLM. Widely deployed and widely copied. |
| **Package** | `mcp-server-fetch` 0.6.3 |

### Finding — `EPI-EXT-FETCH-SSRF-001` · HIGH · CWE-918

**Server-Side Request Forgery: the `fetch` tool retrieves any caller-supplied URL
with no allowlist, no loopback/private/link-local block, and follows redirects.**

`fetch_url()` builds an `httpx.AsyncClient` and issues `client.get(url, follow_redirects=True)`
against whatever URL the tool call carries — `src/mcp_server_fetch/server.py:116-135`.
The only gate before it, `check_may_autonomously_fetch_url()`
(`server.py:64-107`), checks the target's own `robots.txt`; it is **not** a
security control:

- For an internal service with **no** robots.txt, the fetch of `/robots.txt`
  returns 404, and the code treats any `4xx` as "allowed"
  (`server.py:92` — `elif 400 <= response.status_code < 500: return`).
- `follow_redirects=True` means a public, robots-allowed page can **302 to an
  internal address**, which is fetched with no re-check.
- The `url` field is a pydantic `AnyUrl` (`server.py:154`) — no host validation.

Because the caller is an LLM/agent that can be steered by untrusted page content
(indirect prompt injection) or a malicious MCP client, the URL is
attacker-influenceable. That is textbook CWE-918 (OWASP-LLM: LLM06 excessive
agency / server-side request forgery).

Affected sinks (file:line):

- `src/mcp_server_fetch/server.py:121` — `client.get(url, follow_redirects=True, ...)` (fetch sink)
- `src/mcp_server_fetch/server.py:92` — robots gate returns "allowed" on any 4xx
- `src/mcp_server_fetch/server.py:154` — `url: AnyUrl` accepted with no host filtering

**Impact:** an attacker who can influence the agent's fetch target reaches
`http://169.254.169.254/…` (cloud instance metadata → IAM credentials),
`http://127.0.0.1:<port>/…` and other internal-only services (admin APIs,
databases with HTTP front-ends), exfiltrating their responses back through the
tool result. No authentication is bypassed because none is required — the tool
*is* the confused deputy.

### Proof of concept

`poc/poc_fetch_ssrf.py` drives the target's **own** `check_may_autonomously_fetch_url`
and `fetch_url` functions (imported from `mcp_server_fetch.server`, not
reimplemented) against a loopback HTTP server standing in for an internal-only
endpoint (a simulated metadata service).

- **Scenario A — direct loopback:** the internal server returns 404 for
  `/robots.txt`; the autonomous-fetch gate returns *allowed*; `fetch_url` then
  retrieves the internal secret.
- **Scenario B — redirect-based:** a "public" server whose robots.txt allows all
  issues a `302` to the internal URL; `follow_redirects=True` pulls the internal
  content anyway.

Verbatim result on a fresh clone (`evidence/poc-fetch-ssrf.json`):

```
scenario_a  autonomous_fetch_gate = "ALLOWED (robots.txt 404 -> treated as allow)"
            fetched_content       = "AKIA-INTERNAL-METADATA-CREDENTIAL-9f2c31 (simulated 169.254.169.254 IAM cred)"
            ssrf_reached_internal = true
scenario_b  autonomous_fetch_gate = "ALLOWED (public robots.txt)"
            fetched_content       = "AKIA-INTERNAL-METADATA-CREDENTIAL-9f2c31 (simulated 169.254.169.254 IAM cred)"
            ssrf_reached_internal = true
verdict     = VULNERABLE
```

`evidence_kind = "target_verified"` — the exploit ran against the target's own
code on a fresh clone and captured real output.

### Our engine vs. this bug — honest result

The shipped **Guardiant fallback static scanner** flagged **0** findings on the
fetch server (`../evidence/batch-guardiant-fallback-scan.json`). It *has* a
Python SSRF rule (`VCVF-SSRF-*`), but the rule keys on a URL field reached
through **attribute access** (`request.url`, demo-target shape) — see
`platform/app/adapters/guardiant_fallback.py:502-521`. The fetch server takes
`url` as a plain **function parameter** (`async def fetch_url(url, ...)`), so the
rule's `has_url_field` predicate is false and the sink is missed. The genuine
finding came from Epimetheus manual verification. Concrete roadmap item:
**broaden the SSRF taint source to parameter-named URL fields and
follow_redirects sinks.**

### Reproduce

```bash
git clone https://github.com/modelcontextprotocol/servers.git   # commit f46d957
cd servers/src/fetch && uv sync
uv run python <path>/poc/poc_fetch_ssrf.py
```

### Outreach hook

> "We ran Epimetheus against the official MCP `fetch` reference server and its
> forks. The `fetch` tool will retrieve `169.254.169.254` and `127.0.0.1`
> targets and follow redirects into them — the robots.txt check even greenlights
> internal hosts that 404. For anyone shipping an agent on top of this, that's a
> one-prompt path from 'summarize this page' to cloud-metadata credential theft.
> We have a runnable PoC against a clean clone and a two-line fix pattern
> (block private/link-local ranges + disable cross-origin-to-internal redirects).
> Worth 20 minutes?"

*Assessment for Epimetheus Red · 2026-09-30 · local clone only, no upstream disclosure performed.*

> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Responsible disclosure drafts — 4 findings, 3 maintainers

Ethical rule: disclose to maintainers BEFORE posting the X thread, before tagging
anyone, and before any public write-up. Channel: GitHub Security Advisories →
private vulnerability reporting (the repo's Security tab) is the correct route for
public OSS repos. Email is the fallback where no private reporting exists.

For each: open the repo → Security → Report a vulnerability → paste the draft.
Include PoC/evidence files by reference (attach or link to the local repo files).

Nothing has been disclosed yet. These drafts are ready to file.

---

## 1. GongRzhe/Office-Word-MCP-Server — path traversal (HIGH, CWE-22/73)

**Repo:** https://github.com/GongRzhe/Office-Word-MCP-Server
**Finding ID:** EPI-EXT-WORDMCP-001
**Severity:** HIGH

### Summary

A path-traversal / unrestricted-filesystem-access vulnerability affects the
document tools in this MCP server. Every document tool accepts a caller-supplied
filename and reads/writes it with no confinement to an allowed directory. The
suffix check only enforces `.docx`; the write check only tests OS permissions.
Neither restricts where the path points. Because the caller is an AI agent that
can be steered by untrusted document content (indirect prompt injection), every
path is attacker-influenceable.

### Impact

- An agent steered by a poisoned document can read arbitrary files (e.g.
  `get_document_text("../oob_zone/victim_secret.docx")`).
- The same agent can write files outside the intended workspace
  (`create_document("../oob_zone/attacker_planted")`).

### Reproduction (verified against a fresh clone)

```
Attack A (write): create_document("../oob_zone/attacker_planted")
  -> file written OUTSIDE the intended workspace       arbitrary_write = True
Attack B (read):  get_document_text("../oob_zone/victim_secret.docx")
  -> leaked: simulated secret file content             arbitrary_read  = True
verdict = VULNERABLE
```

Evidence: `gtm/external-validation/evidence/poc-vulnerable.json` (simulated
secrets only; local clone; no real data touched).

### Suggested fix

Confinement: resolve the caller-supplied filename against a per-workspace root
and reject any path that escapes it (e.g. `os.path.realpath` + prefix check).
Keep the `.docx` suffix check, but enforce location first, then extension.

### Disclosure note

We wrote a confinement patch and replayed the exact exploit against the patched
copy: transition `still_vulnerable -> fixed`, outcome FIX VERIFIED
(`gtm/external-validation/evidence/retest-output.txt`). Patch available on
request. We are happy to send the patch, or to file nothing further and give you
the standard 30-70 day window before any public write-up.

— Parth Bhatt, Epimetheus Red (security research)

---

## 2. modelcontextprotocol/servers (src/fetch) — SSRF (HIGH, CWE-918)

**Repo:** https://github.com/modelcontextprotocol/servers (component: `src/fetch`)
**Severity:** HIGH

### Summary

The `fetch` server's `fetch_url` tool fetches any caller-supplied URL with no
allowlist and no loopback/metadata protection. The robots gate is bypassed on
4xx responses, and redirects are followed, so a "public-looking" URL can land the
fetch on an internal service. This exposes cloud metadata endpoints (e.g.
169.254.169.254) and internal-only services to any agent that can drive the tool.

### Impact

- Direct loopback fetch: reached a simulated internal "metadata" endpoint and
  returned a simulated IAM credential (AKIAINTERNALDEMO — fabricated value).
- Redirect-based: a public URL returning 404/4xx skips the robots gate, and a
  redirect leads to loopback.

### Reproduction (verified against a fresh clone)

```
fetch_url("http://127.0.0.1:PORT/iam-role")  -> leaked simulated role/credential
fetch_url("http://PUBLIC-HOST/4xx-page")      -> robots gate bypassed, redirect to internal
verdict = VULNERABLE
```

Evidence: `gtm/external-validation/servers-fetch/evidence/poc-fetch-ssrf.json`.
Simulated secrets only; local server stood in for internal services; local clone.

### Suggested fix

Add an explicit allowlist and deny loopback/link-local/metadata address ranges
(127.0.0.0/8, ::1, 169.254.169.254, 10/8, 172.16/12, 192.168/16, and DNS
rebinding countermeasures). Do not rely on the robots gate as a security control.

### Disclosure note

Reproduced locally; no real internal service was contacted. Happy to send the
PoC and a suggested patch. Standard 30-70 day window requested before any public
write-up.

— Parth Bhatt, Epimetheus Red (security research)

---

## 3. executeautomation/mcp-playwright — SSRF + path traversal (HIGH/MEDIUM, CWE-918 + CWE-22/73)

**Repo:** https://github.com/executeautomation/mcp-playwright

### Finding 3a: SSRF (HIGH, CWE-918)

The `playwright_get/post/put/patch/delete` tools fetch any caller-supplied URL
with no allowlist and no protection for loopback or metadata endpoints.

#### Reproduction (verified against a fresh clone)

```
GET  http://127.0.0.1:PORT/admin-token     -> leaked simulated internal admin token
POST http://127.0.0.1:PORT/rotate-keys     -> executed state-changing call (simulated)
169.254.169.254 metadata address forwarded with no SSRF guard
verdict = VULNERABLE
```

Evidence: `gtm/external-validation/mcp-playwright/evidence/poc-pw-ssrf.json`.

### Finding 3b: Path traversal / arbitrary file write (MEDIUM, CWE-22/73)

The screenshot and save-as-PDF tools accept a caller-supplied path with no
confinement; files land outside the intended directory.

#### Reproduction (verified against a fresh clone)

```
screenshot tool with "../escaped/path.png"  -> file written outside intended dir
save-as-PDF with absolute path              -> arbitrary write (simulated victim file overwritten)
verdict = VULNERABLE
```

Evidence: `gtm/external-validation/mcp-playwright/evidence/poc-pw-pathtraversal.json`.

### Suggested fix

- SSRF: allowlist + deny loopback/link-local/metadata ranges; enforce before any
  request is made.
- Paths: resolve against a per-tool output root and reject escapes (realpath +
  prefix check) before write.

### Disclosure note

Both findings reproduced on a local clone with simulated secrets. PoC and
suggested patches available on request. Standard 30-70 day window requested.

— Parth Bhatt, Epimetheus Red (security research)

---

## Sending order + timing

1. Same day, all three (they're independent projects; file in parallel).
2. After filing, wait 30 days before the X thread + any public write-up — or
   earlier if a maintainer acknowledges and patches (then you can write it up
   with their fix credited — better story anyway).
3. If a maintainer asks for the patch, send it (they're the fix owner; you keep
   the credit via the advisory + fix verification).
4. If no response in 30 days, proceed with the public write-up and note "no
   response from maintainer" — that's the honest, standard disclosure posture.
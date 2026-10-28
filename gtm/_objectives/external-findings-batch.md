> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - More external validation: find + verify real vulns in 3 public OSS MCP servers.

CONTEXT
We already have ONE proven external finding: a CWE-22/73 path traversal in GongRzhe/Office-Word-MCP-Server,
reproduced with PoC + retest (see gtm/external-validation/). Goal now: turn one proof point into a PORTFOLIO
of 3-5, each usable as a warm outreach hook. This is legitimate security research on PUBLIC code, LOCAL clone only.

HARD RULES
- Claude runtime, model claude-opus-5-5. Analysis + local security research only.
- LOCAL clones only. NO upstream PRs, NO issues filed on their repos, NO disclosure to third parties. NO pushing their code anywhere.
- ABSOLUTELY NO FABRICATION. A finding only counts if you REPRODUCE it with a runnable PoC against a fresh local clone and capture real output. If you cannot reproduce it, do not report it — say so.
- Each finding must carry evidence_kind="target_verified" (matches the platform's honest taxonomy).
- Run our OWN engines against each (Guardiant static scan + manual verification), not just manual review, so it demonstrates Epimetheus finding it.

TARGETS (all confirmed public + live on GitHub; pick the ones with real reachable vulns — do not force a finding):
1. mark3labs/mcp-filesystem-server  (Go filesystem MCP — path traversal / symlink escape candidates)
2. executeautomation/mcp-playwright  (browser automation MCP — SSRF / arbitrary navigation / file access candidates)
3. bytebase/dbhub                    (database MCP — SQL exposure / read-only bypass / connection-string leak candidates)
4. modelcontextprotocol/servers      (official reference servers — the filesystem/fetch ones are the surface)

FOR EACH CONFIRMED FINDING, produce under gtm/external-validation/<repo-name>/:
- README.md: the vuln, CWE + OWASP-LLM mapping, exact file:line, severity, and WHY it matters for an agent using this tool
- poc/: a runnable PoC script that reproduces it against a fresh clone (like the Office-Word one)
- evidence/: captured real output proving exploit + (where possible) our engine flagging it
- A one-paragraph "outreach hook" — how you'd open a conversation with this project's maintainer/company

DELIVERABLE
- Aim for 3 solid verified findings (more is better, but verified-only). If a target has nothing real, say so explicitly and move on — a smaller honest set beats padded claims.
- Branch feat/external-findings-batch, no push to master. Final comment: table of {repo, vuln, CWE, severity, reproduced? y/n, evidence path}.
- This is what makes prospects take a call. Every finding is a warm intro. Quality and truth over quantity.

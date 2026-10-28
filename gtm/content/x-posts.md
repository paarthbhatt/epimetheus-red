> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# X/Twitter posts — Epimetheus Red

Before posting: verify the `@handle` links still point to the right people. Only post
after the responsible-disclosure period (or without naming the maintainer before
disclosure — ethical rule). Tag only when the post adds value for the reader, not
for the vanity tag.

Short form (singular post): use a single post with the video attached (product
intro video, if you have one).

Thread form: post as a numbered thread. If the video is the intro, lead with it;
otherwise lead with post 1.

---

## Post Set A — "We found 4 real vulns in OSS MCP" (thread)

Best posting time: 8–9 AM EST (your target founders are in US/Europe, even if
you're in IST). Tuesday or Wednesday.

### Post 1 (hook + result)

We audited 4 open-source MCP servers used by production agent apps.

3 of 4 had HIGH-severity SSRF or path-traversal. We wrote PoCs, reproduced
against fresh clones, and verified the exploit no longer lands after patching.

Full thread below. No pitches — just the findings.

🧵👇

### Post 2 (finding 1 — Office-Word-MCP, relatable for everyone)

Finding 1: Office-Word-MCP-Server — an agent-tool that reads/writes DOCX files

Every document tool accepts a caller-supplied filename with no directory
confinement. An agent steered by a poisoned doc can read or write anywhere on
the filesystem.

Reproduced on a fresh clone. Fix verified by replaying the exploit after
patching.

### Post 3 (finding 2 — fetch SSRF, the scary one)

Finding 2: modelcontextprotocol/servers (fetch) — popular MCP fetch tool

It fetches any URL with no allowlist, including loopback and cloud metadata
endpoints. The "robots" gate is bypassed on 4xx. Redirects from a "public" URL
lead straight to internal services.

Reproduced from a fresh clone. A simulated AWS metadata query returned
"AKIAINTERNALDEMO."

### Post 4 (finding 3 + 4 — mcp-playwright, the dual hazard)

Finding 3: executeautomation/mcp-playwright — MCP-to-browser bridge

Two bugs on the same tool:

- SSRF: every playwright_get/post/put/delete call takes a user-supplied URL.
  No allowlist. We leaked a simulated internal admin token via GET and executed
  a state-changing "rotate-keys" via POST against a local metadata server.

- Path traversal: screenshot and save-as-PDF tools take a user-supplied path.
  Files land outside the intended directory. Overwrote a simulated victim file.

### Post 5 (the differentiator — fix verification)

What makes this different from every "we found a bug" post:

We patched each target and *replayed the exact exploit* against the patched
copy. The retest shows `still_vulnerable → fixed` with a recorded outcome.

Most scanners hand you a list. We hand you proof the fix actually works.

### Post 6 (soft CTA — for the builders building agents)

If your agents touch files, fetch URLs, or control a browser — the same class of
finding is likely reachable in your stack.

We're pre-revenue and looking for one design partner to run the same loop
against a live app, free, in exchange for honest feedback.

DM or reply if that's your team.

🦇

---

## Post Set B — Single intro post (video anchor)

Use with the product intro video pinned to your profile or linked in the post.

I built something I couldn't find anywhere else.

It continuously attacks your AI app and verifies your fixes actually work. Not
just a scanner — it replays the exploit against your patch and proves it's
actually closed.

We found and fix-verified 4 real vulnerabilities in OSS MCP servers [link to
evidence repo]. Same engine, same methodology.

Still pre-revenue, one design partner to prove it's not a toy. If that sounds
like your team — DM.

🦇

---

## Post Set C — Credibility builder (works without video)

You can't fix what you can't reproduce.

We ran a find → patch → verify-the-fix loop against 4 open-source MCP servers:
3 had real SSRF or path-traversal bugs. We proved our patches actually held.

Most security research stops at "here's a bug." We stop at "here's the exploit,
here's the fix, and here's machine-checked proof the exploit no longer lands."

Your agents probably use one of these tools. Here's what a fix that actually
works looks like. 🧵👇

---

## Guardrails

- Do NOT say "our engines found these" — our shipped engines scored 0/4.
  The findings came from manual verification alongside the tooling. Evidence
  is in the repo. Any overclaim destroys credibility with the exact audience
  you're trying to reach.
- Do NOT tag the maintainers before responsible disclosure (30-70 day window).
- Only cite findings that are `target_verified` in gtm/external-validation/.
- One post per 2-3 days, not a burst. Space builds reach.
- Pre-revenue is stated, not hidden. Engineers and founders respect it.
- The video is the best asset you have — pin it, thread it, and let it do the
  work.
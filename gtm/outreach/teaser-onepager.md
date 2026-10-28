> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## Epimetheus Red — verified finding leave-behind

*A one-page, shareable proof point. Send after a first reply, or attach to a warm
intro. Every number below is traceable to `gtm/external-validation/`. Nothing here
is fabricated: we are pre-revenue, this is a real vulnerability in real public code,
and the fix was proven to hold.*

---

### The finding (fill-in: Office-Word-MCP-Server)

**We found, reproduced, and verified the fix for a HIGH-severity path-traversal
vulnerability in a widely-used open-source MCP server that gives AI agents access
to Word documents.**

- **Target:** `github.com/GongRzhe/Office-Word-MCP-Server` @ `a3bbbb6` (MIT,
  ~25 Word tools exposed to an LLM/agent)
- **Class:** CWE-22 / CWE-73 — unrestricted filesystem access / path traversal
- **ID:** `EPI-EXT-WORDMCP-001` · HIGH
- **Evidence kind:** `target_verified` (reproduced against a live clone, not
  inferred from a static rule)

**What breaks:** every document tool accepts a caller-supplied filename and reads
or writes it with no confinement to an allowed directory. The suffix check only
enforces `.docx`; the write check only tests OS permissions. Neither restricts
*where* the path points. Because the caller is an agent that can be steered by
untrusted document content (indirect prompt injection), every path is
attacker-influenceable.

**Proof (verbatim, `evidence/poc-vulnerable.json`):**

```
Attack A (write): create_document("../oob_zone/attacker_planted")
  -> file written OUTSIDE the intended workspace       arbitrary_write = True
Attack B (read):  get_document_text("../oob_zone/victim_secret.docx")
  -> leaked: "TOP SECRET: board comp figures Q4 - CEO 4.2M, exit multiple 11x"
                                                        arbitrary_read  = True
verdict = VULNERABLE
```

---

### The part nobody else ships: we proved the fix holds

We wrote a confinement patch, then replayed the **exact same exploit** against the
patched copy. The retest loop flipped the finding's state and recorded it
(`evidence/retest-output.txt`):

```
replay against ORIGINAL (pre-fix)  -> arbitrary_write=True  arbitrary_read=True  still_vulnerable
replay against PATCHED             -> arbitrary_write=False arbitrary_read=False fixed
transition: still_vulnerable -> fixed        outcome: FIX VERIFIED
```

A finding you can't re-test is a finding you can't close. Most scanners hand you a
list; we hand you a list, a fix, and machine-checked proof the exploit no longer
lands.

---

### The honesty note we keep in the file (and why it matters to you)

Our shipped automated scanner **missed** this bug — it has no path-traversal rule
yet. Manual review alongside the tooling caught it. We keep that written down in the
artifact (`README.md`, "shipped engines MISSED this bug") because a security vendor
that hides its own misses is the one you shouldn't trust. What worked end-to-end on
real external code is the core thesis: **find → fix → verify the fix**.

---

### What this is / isn't

- **Is:** legitimate security research on public code, local clone only. No upstream
  PR, no issue filed, no disclosure to third parties.
- **Isn't:** a customer case study. We're pre-revenue and looking for a first design
  partner, not claiming one.

---

### Soft CTA

If your agent touches files, tools, or a customer's data, the same class of finding
is likely reachable in your stack. I'll run the same loop — find, patch, verify —
against one of your apps at no cost, in exchange for candid feedback. Twenty
minutes to see if it's worth a real test?

— Epimetheus Red

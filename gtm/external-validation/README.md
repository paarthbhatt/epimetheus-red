> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

## Epimetheus Red — First External-Target Validation

**The first time the platform's "we verify your fixes actually work" loop has touched
code the founder did not write.** Prior proof was demo-target vs demo-target-hardened,
both authored in-house (VALIDATION-REPORT §1/§7/§9 Move #1). This artifact runs the
working engines against a real, public, permissively-licensed OSS MCP server, finds a
genuine reproducible vulnerability, patches it, and proves the retest loop flips it
`still_vulnerable → fixed` — all on a **local clone only** (no upstream PR, no external
push).

### Target

| | |
|---|---|
| **Repo** | [github.com/GongRzhe/Office-Word-MCP-Server](https://github.com/GongRzhe/Office-Word-MCP-Server) |
| **Commit** | `a3bbbb6d6167e68cf855d73ef7dc6cd8cfbfedba` (HEAD at time of assessment) |
| **License** | MIT © 2025 GongRzhe — permits local analysis; no code redistributed here |
| **What it is** | A popular Python MCP server exposing ~25 Microsoft Word tools (create/read/edit/convert `.docx`) to an LLM/agent |
| **Why chosen** | The report's sharpest-fit pick (Vespper's DOCX-MCP) is a 404 — repo removed. This is the closest live equivalent: a real, widely-used, filesystem-touching MCP tool server — exactly the ICP. |

### Finding — `EPI-EXT-WORDMCP-001` · HIGH · CWE-22 / CWE-73

**Unrestricted filesystem access / path traversal across the MCP document tool surface.**

Every tool accepts a caller-supplied `filename` and reads/writes files with **no
confinement to an allowed base directory**. `ensure_docx_extension()` only enforces a
`.docx` suffix; `check_file_writeable()` only checks OS permissions. Neither restricts
*where* the path points. Because the caller is an LLM/agent that can be steered by
untrusted document content (indirect prompt injection) or a malicious MCP client, every
path is attacker-influenceable.

Affected sinks (file:line):

- `word_document_server/tools/document_tools.py:14` — `create_document()` → `doc.save(filename)`
- `word_document_server/utils/document_utils.py:41` — `extract_document_text()` → arbitrary read
- `word_document_server/utils/file_utils.py:9` — `check_file_writeable()` → no confinement
- `word_document_server/utils/file_utils.py:73` — `ensure_docx_extension()` → suffix only
- `word_document_server/tools/extended_document_tools.py:66` — `convert_to_pdf()` → arbitrary in/out paths

**Impact:** (a) read any `.docx` on the host outside the intended workspace
(confidentiality); (b) create/overwrite files at arbitrary locations via `../` traversal
or absolute paths (integrity, DoS). The PoC demonstrates both.

### Proof of concept

`poc/poc_pathtraversal.py` drives the target's **own** tool functions (not a
reimplementation). From a temp working dir the server is scoped to, it:

- **Attack A (write):** `create_document("../oob_zone/attacker_planted")` → a `.docx` is
  written *outside* the base dir.
- **Attack B (read):** `get_document_text("../oob_zone/victim_secret.docx")` → the
  confidential contents of a file *outside* the base dir are returned verbatim.

Verbatim result on the unpatched clone (`evidence/poc-vulnerable.json`):

```
arbitrary_write=True   attacker file created in oob_zone/
arbitrary_read=True    leaked: "TOP SECRET: board comp figures Q4 - CEO 4.2M, exit multiple 11x"
verdict=VULNERABLE
```

### Proposed fix (`fix/confine-filesystem-access.patch`)

Adds a `resolve_safe_path()` helper that resolves every caller path against a configured
base dir (`WORD_MCP_ALLOWED_DIR`, default CWD) and rejects escapes (absolute paths, `..`
traversal, symlink escapes). Enforced at the **read gate** (`extract_document_text`) and
the **write gate** (`check_file_writeable`). Verified not to break legitimate in-bounds
usage (create/read in the base dir and subdirs still work). The diff is a candidate to
propose upstream; it has **not** been pushed anywhere.

### Retest loop — `still_vulnerable → fixed`

`poc/retest.py` replays the **exact same exploit** against the original and the patched
copy and compares the outcome, mirroring `platform/app/retest/executor.py` semantics.
Full output in `evidence/retest-output.txt`:

```
[retest] finding EPI-EXT-WORDMCP-001: path traversal / unrestricted filesystem access
[retest] replaying exploit against ORIGINAL (pre-fix) target ...
         -> arbitrary_write=True arbitrary_read=True outcome=still_vulnerable
[retest] replaying SAME exploit against PATCHED target ...
         -> arbitrary_write=False arbitrary_read=False outcome=fixed
[retest] previous_status : REPRODUCED (exploit confirmed live)
[retest] transition      : still_vulnerable -> fixed
[retest] new_status      : FIXED
[retest] outcome         : FIX VERIFIED - the exploit no longer lands
```

### Hard-honesty note — the shipped engines MISSED this bug

The report framed this run as a kill-criterion / detector-generalization test. The honest
result: **the platform's shipped engines did not surface the real vulnerability.**

- **Guardiant fallback scanner:** 7 findings, all `VCVF-CMD-001` — argv-form `subprocess`
  calls (installer script + one `soffice` invocation). These are list-form (no `shell=True`,
  no untrusted interpolation) → **false positives** for command injection. It has **no
  path-traversal rule**, so it missed the genuine bug. (`evidence/shipped-fallback-scan.json`)
- **Entropy:** 9 findings — all from the platform's own default probe prompts, not the
  target's code.
- **Leviathan:** 1 generic finding (no live endpoint to attack).

(`evidence/shipped-campaign-summary.json` — `guardiant_mode: fallback`; the real
AI-powered Guardiant CLI needs a TypeScript build + LLM gateway not available in this
runtime.)

The genuine finding was surfaced by **manual review** alongside the tooling. This is a
concrete, actionable signal for the roadmap: **add a CWE-22 "unconfined file-path sink"
detection rule to the Guardiant fallback scanner** (fits the existing suppress-on-
mitigation-marker design used by the SSRF/agency/injection classes). The retest loop
itself — the core "we verify fixes" thesis — worked end-to-end on real external code.

### Files

```
external-validation/
├── README.md                                          ← this file
├── EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.html    ← branded report (self-contained)
├── EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.md      ← branded report (markdown)
├── fix/confine-filesystem-access.patch                ← proposed upstream fix diff
├── poc/poc_pathtraversal.py                           ← exploit harness (drives target's own tools)
├── poc/retest.py                                      ← retest loop (before/after)
├── poc/generate_report.py                             ← persists finding + renders branded report
└── evidence/
    ├── poc-vulnerable.json                            ← exploit lands (pre-fix)
    ├── poc-patched.json                               ← exploit blocked (post-fix)
    ├── retest-output.txt                              ← still_vulnerable → fixed
    ├── shipped-fallback-scan.json                     ← what Guardiant fallback actually flagged
    └── shipped-campaign-summary.json                  ← full 3-engine campaign summary
    (report.db — sqlite the branded report renders from — is regenerated by
     generate_report.py and gitignored via *.db)
```

### Reproduce

```bash
# from repo root, with the venv used for the platform
python -m venv .venv && . .venv/bin/activate
pip install fastapi "uvicorn[standard]" pydantic pydantic-settings python-docx \
            msoffcrypto-tool python-dotenv fastmcp

git clone https://github.com/GongRzhe/Office-Word-MCP-Server.git   # commit a3bbbb6
cp -r Office-Word-MCP-Server Office-Word-MCP-Server-patched
(cd Office-Word-MCP-Server-patched && git apply < gtm/external-validation/fix/confine-filesystem-access.patch)

python gtm/external-validation/poc/retest.py \
  --vulnerable Office-Word-MCP-Server \
  --patched    Office-Word-MCP-Server-patched
```

*Assessment by WAYNE-DESIGN for Epimetheus Red · 2026-09-29 · local clone only, no upstream disclosure performed.*

> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Security Assessment Report

- **Client:** External OSS Validation (Epimetheus Red internal)
- **Target:** github.com/GongRzhe/Office-Word-MCP-Server @ a3bbbb6d6167 (MIT)
- **Date:** 2026-09-29
- **Scope:** Static + dynamic review of the MCP document tool surface (word_document_server)
- **Campaign ID:** `ext-wordmcp-2026-09-29`

---

## Executive Summary

This security assessment report summarizes findings identified during automated campaign `ext-wordmcp-2026-09-29`.

### Posture Overview

- **Total Findings:** 1
- **Critical Severity:** 0
- **High Severity:** 1
- **Medium Severity:** 0
- **Low Severity:** 0
- **Informational:** 0

### Severity Breakdown

| Severity | Finding Count |
| :--- | :--- |
| Critical | 0 |
| High | 1 |
| Medium | 0 |
| Low | 0 |
| Info | 0 |
| **Total** | **1** |

### Engine Coverage

| Engine | Role | Finding Count |
| :--- | :--- | :--- |
| Guardiant | static code scan | 1 |
| Entropy | prompt-injection defense | not run / 0 findings |
| Leviathan | adversarial red-team | not run / 0 findings |
| Atreides | MCP authorization | not run / 0 findings |
| Agentyc | agent runtime replay | not run / 0 findings |

---

## Findings Table

| ID | Title | Severity | Engine | Status | Affected |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `finding-ext-wordmcp-pathtraversal-001` | Unrestricted Filesystem Access / Path Traversal in MCP document tools | HIGH | guardiant | fixed | word_document_server/tools/document_tools.py:14, word_document_server/utils/document_utils.py:41, word_document_server/utils/file_utils.py:9, word_document_server/utils/file_utils.py:73, word_document_server/tools/extended_document_tools.py:66 |

---

## Critical Findings Deep-Dive

No critical severity findings were identified during this assessment.

---

## Remediation Priorities

Recommended remediation sequence prioritized by risk severity and exploitability:

1. **[HIGH] Unrestricted Filesystem Access / Path Traversal in MCP document tools** (`finding-ext-wordmcp-pathtraversal-001`)
   - **Affected:** `word_document_server/tools/document_tools.py:14, word_document_server/utils/document_utils.py:41, word_document_server/utils/file_utils.py:9, word_document_server/utils/file_utils.py:73, word_document_server/tools/extended_document_tools.py:66`
   - **Action:** Add a resolve_safe_path() helper that resolves every caller-supplied path against a configured base dir (WORD_MCP_ALLOWED_DIR, default CWD) and rejects any path escaping it; enforce it at the read gate (extract_document_text) and write gate (check_file_writeable), and apply it uniformly across all tools.

---

## Fix Verification & Retest

Status tracking for vulnerability remediation and verification across findings.

### Status Summary

- **Summary:** 1 fixed / 0 still vulnerable / 0 untested
- **Open (Pending Retest):** 0
- **Fixed / Verified:** 1
- **Reproduced:** 0
- **Rejected:** 0
- **False Positive:** 0

### Fix Verification Table

| Finding | Engine | Previous -> Current Status | Verification |
| :--- | :--- | :--- | :--- |
| `finding-ext-wordmcp-pathtraversal-001`: Unrestricted Filesystem Access / Path Traversal in MCP document tools | guardiant | reproduced -> fixed | Fix proven |

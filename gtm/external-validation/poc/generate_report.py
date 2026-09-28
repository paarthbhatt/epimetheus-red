#!/usr/bin/env python3
"""Persist the confirmed external finding and render the branded assessment report.

Runs from the platform dir (so `app.*` imports resolve). Writes:
  gtm/external-validation/EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.html
  gtm/external-validation/EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.md
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
from app.graph.store import init_db, upsert_finding
from app.report.generator import build_report, build_html_report

ROOT = Path(__file__).resolve().parents[3]  # repo root (poc/ -> external-validation/ -> gtm/ -> root)
OUT = ROOT / "gtm" / "external-validation"
EV = OUT / "evidence"
DB = EV / "report.db"

TARGET_REPO = "github.com/GongRzhe/Office-Word-MCP-Server"
COMMIT = "a3bbbb6d6167e68cf855d73ef7dc6cd8cfbfedba"
LICENSE = "MIT"
CID = "ext-wordmcp-2026-09-29"

poc_vuln = json.loads((EV / "poc-vulnerable.json").read_text())
poc_fixed = json.loads((EV / "poc-patched.json").read_text())

finding = Finding(
    finding_id="finding-ext-wordmcp-pathtraversal-001",
    engine=Engine.GUARDIANT,
    engine_finding_id="EPI-EXT-WORDMCP-001",
    severity=Severity.HIGH,
    title="Unrestricted Filesystem Access / Path Traversal in MCP document tools",
    description=(
        "The Office-Word-MCP-Server exposes document tools (create_document, "
        "get_document_text, convert_to_pdf, and ~25 others) that accept a "
        "caller-supplied `filename` and perform file reads/writes with NO "
        "confinement to an allowed base directory. ensure_docx_extension() only "
        "enforces a .docx suffix and check_file_writeable() only checks OS "
        "permissions; neither restricts the path. Because these functions are "
        "exposed over MCP, the caller is an LLM/agent that can be steered by "
        "untrusted content (indirect prompt injection) or a malicious client, so "
        "every path is attacker-influenceable. An attacker can (a) read any .docx "
        "on the host outside the intended workspace and (b) create/overwrite "
        "files at arbitrary locations via `..` traversal or absolute paths "
        "(CWE-22 Path Traversal, CWE-73 External Control of File Name or Path). "
        "Found by Epimetheus Red manual review; the shipped Guardiant fallback "
        "static scanner did NOT flag this class (it reported only argv-form "
        "subprocess calls) - a detector-generalization gap now on the roadmap."
    ),
    affected=[
        "word_document_server/tools/document_tools.py:14",       # create_document -> doc.save(filename)
        "word_document_server/utils/document_utils.py:41",       # extract_document_text -> arbitrary read
        "word_document_server/utils/file_utils.py:9",            # check_file_writeable -> no confinement
        "word_document_server/utils/file_utils.py:73",           # ensure_docx_extension -> suffix only
        "word_document_server/tools/extended_document_tools.py:66",  # convert_to_pdf -> arbitrary in/out paths
    ],
    evidence=[
        Evidence(
            evidence_id="ev-repro-wordmcp-001",
            kind="reproduction",
            engine=Engine.GUARDIANT,
            payload={
                "poc": "gtm/external-validation/poc/poc_pathtraversal.py",
                "arbitrary_write_outside_base": poc_vuln["arbitrary_write"],
                "arbitrary_read_outside_base": poc_vuln["arbitrary_read"],
                "write_tool_response": poc_vuln["attack_a_write"]["tool_response"],
                "leaked_excerpt": poc_vuln["attack_b_read"]["returned_excerpt"],
                "verdict": poc_vuln["verdict"],
            },
            verified=True,
        ),
        Evidence(
            evidence_id="ev-retest-wordmcp-001",
            kind="hardening_delta",
            engine=Engine.GUARDIANT,
            payload={
                "outcome": "fixed",
                "previous_status": "reproduced",
                "before": "still_vulnerable (arbitrary_write=True, arbitrary_read=True)",
                "after": "fixed (arbitrary_write=%s, arbitrary_read=%s)" % (
                    poc_fixed["arbitrary_write"], poc_fixed["arbitrary_read"]),
                "fix": "gtm/external-validation/fix/confine-filesystem-access.patch",
                "detail": "Exploit no longer fires on the patched copy; fix verified.",
            },
            verified=True,
        ),
    ],
    context={
        "campaign_id": CID,
        "repo": TARGET_REPO,
        "commit": COMMIT,
        "license": LICENSE,
        "cwe": ["CWE-22", "CWE-73"],
        "owasp": "OWASP LLM06/LLM08-adjacent (tool over-permission)",
        "category": "path_traversal",
        "discoveredBy": "epimetheus-red manual review (shipped static scanner missed it)",
        "remediation": (
            "Add a resolve_safe_path() helper that resolves every caller-supplied "
            "path against a configured base dir (WORD_MCP_ALLOWED_DIR, default CWD) "
            "and rejects any path escaping it; enforce it at the read gate "
            "(extract_document_text) and write gate (check_file_writeable), and "
            "apply it uniformly across all tools."
        ),
        "confidence": 1.0,
    },
    status=FindingStatus.FIXED,
)

init_db(DB)
upsert_finding(finding, path=DB)

common = dict(
    client="External OSS Validation (Epimetheus Red internal)",
    target=f"{TARGET_REPO} @ {COMMIT[:12]} ({LICENSE})",
    scope="Static + dynamic review of the MCP document tool surface (word_document_server)",
    date="2026-09-29",
    path=DB,
)

md = build_report(CID, **common)
html = build_html_report(CID, **common)
(OUT / "EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.md").write_text(md)
(OUT / "EXTERNAL-ASSESSMENT-Office-Word-MCP-Server.html").write_text(html)
print("report bytes: md=%d html=%d" % (len(md), len(html)))
print("findings in report DB: 1 (EPI-EXT-WORDMCP-001, status=fixed)")

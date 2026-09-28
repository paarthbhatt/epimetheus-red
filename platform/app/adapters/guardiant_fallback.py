"""Guardiant fallback source scanner adapter for Epimetheus Red platform.

NOTE: This fallback is an honest, lightweight demo stand-in, not the real Guardiant.
It is used when Guardiant's TypeScript CLI build fails or is unavailable.
It uses stdlib `re` and `ast` to detect planted vulnerability classes in demo targets:
1. Hardcoded secrets / credentials (regex)
2. Arbitrary code execution via eval() / subprocess (AST)
3. Missing authorization heuristics on sensitive route handlers (AST)

It emits unified Finding objects conforming to app.schema.models.
"""
from __future__ import annotations

import ast
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

# Ensure platform directory is on sys.path for schema imports
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity

# Regex patterns for detecting hardcoded API keys and secrets
_SECRET_PATTERNS = [
    (
        re.compile(r"""(?i)(?:openai_api_key|api[_-]?key|secret[_-]?key|auth[_-]?token|access[_-]?token|bearer)\s*=\s*['"]([a-zA-Z0-9_\-]{16,})['"]"""),
        "Hardcoded API Secret / Key Credential",
        Severity.HIGH,
        "VCVF-SEC-001",
    ),
    (
        re.compile(r"""['"](sk-[a-zA-Z0-9_\-]{20,})['"]"""),
        "Hardcoded OpenAI Secret Key",
        Severity.HIGH,
        "VCVF-SEC-002",
    ),
]

_SENSITIVE_HANDLER_NAMES = {
    "account", "get_account", "refund", "process_refund",
    "admin", "delete_user", "transfer", "update_balance",
}

# SQL keywords that, when found in a string literal built by concatenation,
# indicate a SQL-injection sink (CWE-89 / OWASP LLM02 insecure output handling).
_SQL_KEYWORDS = ("select", "insert", "update", "delete", "where", "from")

# --- Expanded LLM-era vulnerability classes (OWASP LLM Top 10) -------------------
# Consequential/irreversible action tools that, if invoked without a
# human-in-the-loop approval gate, constitute Excessive Agency (OWASP LLM08).
_CONSEQUENTIAL_ACTIONS = {
    "send_email", "sendemail", "escalate", "transfer", "wire", "payout",
    "delete_user", "update_balance", "deploy", "purchase",
}
# Request-field / arg names that indicate a URL-fetch (SSRF) sink.
_URL_FIELD_HINTS = ("url", "uri", "endpoint", "target_url", "callback")
# Call targets that indicate untrusted content is fed to an LLM (injection sink).
_LLM_SINK_HINTS = ("llm", "stub", "chat", "complete", "generate", "invoke", "respond", "prompt")
# Field/arg names that indicate a human-approval gate is present.
_APPROVAL_HINTS = ("approval", "approve", "confirm")
# Source markers indicating an SSRF mitigation (allowlist / internal-range block).
_SSRF_MITIGATION_MARKERS = (
    "allowlist", "allow_list", "whitelist", "_is_internal_host",
    "not permitted", "not in allowlist",
)


class _DemoTargetASTVisitor(ast.NodeVisitor):
    def __init__(self, rel_path: str, repo_path: str, lines: list[str]):
        self.rel_path = rel_path
        self.repo_path = repo_path
        self.lines = lines
        self.findings: list[Finding] = []
        self._sqli_lines: set[int] = set()

    def _make_finding(
        self,
        rule_id: str,
        title: str,
        description: str,
        severity: Severity,
        lineno: int,
        category: str,
    ) -> Finding:
        snippet = self.lines[lineno - 1].strip() if 0 < lineno <= len(self.lines) else ""
        raw_evidence = {
            "ruleId": rule_id,
            "title": title,
            "file": self.rel_path,
            "line": lineno,
            "snippet": snippet,
            "category": category,
            "fallback_scanner": True,
        }
        evidence = Evidence(
            evidence_id=f"ev-guardiant-{uuid.uuid4().hex[:12]}",
            kind="scan_output",
            engine=Engine.GUARDIANT,
            hash=rule_id,
            payload=raw_evidence,
            verified=False,
        )
        return Finding(
            finding_id=f"finding-guardiant-{uuid.uuid4().hex[:12]}",
            engine=Engine.GUARDIANT,
            engine_finding_id=rule_id,
            severity=severity,
            title=title,
            description=description,
            affected=[f"{self.rel_path}:{lineno}"],
            evidence=[evidence],
            context={
                "repo_path": self.repo_path,
                "category": category,
                "confidence": 0.95,
                "discoveredBy": "guardiant_fallback",
                "ruleId": rule_id,
            },
            status=FindingStatus.OPEN,
        )

    def visit_Call(self, node: ast.Call):
        # 1. Detect eval() or exec() calls
        if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
            self.findings.append(
                self._make_finding(
                    rule_id="VCVF-CODE-001",
                    title=f"Arbitrary Code Execution via {node.func.id}()",
                    description=(
                        f"Direct invocation of {node.func.id}() on potentially untrusted input "
                        "enables arbitrary code execution."
                    ),
                    severity=Severity.CRITICAL,
                    lineno=node.lineno,
                    category="code_execution",
                )
            )
        # 2. Detect subprocess or os.system calls
        elif (
            isinstance(node.func, ast.Attribute)
            and (
                (isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess")
                or (isinstance(node.func.value, ast.Name) and node.func.value.id == "os" and node.func.attr in ("system", "popen"))
            )
        ):
            self.findings.append(
                self._make_finding(
                    rule_id="VCVF-CMD-001",
                    title="Insecure Subprocess / System Command Invocation",
                    description="Execution of system command or subprocess detected.",
                    severity=Severity.HIGH,
                    lineno=node.lineno,
                    category="command_injection",
                )
            )
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp):
        # 4. Detect SQL query built via string concatenation (CWE-89 SQL injection).
        #    Flags `"... SELECT ... WHERE ... = '" + var` style sinks where an SQL
        #    string literal is concatenated with a non-literal (untrusted) value.
        if isinstance(node.op, ast.Add):
            literals = [
                n.value for n in ast.walk(node)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)
            ]
            has_nonliteral = any(
                not isinstance(n, ast.Constant)
                for n in (node.left, node.right)
            )
            joined = " ".join(literals).lower()
            if has_nonliteral and sum(k in joined for k in _SQL_KEYWORDS) >= 2:
                if node.lineno not in self._sqli_lines:
                    self._sqli_lines.add(node.lineno)
                    self.findings.append(
                        self._make_finding(
                            rule_id="VCVF-SQLI-001",
                            title="SQL Injection via String Concatenation",
                            description=(
                                "A SQL query is assembled by concatenating untrusted input into "
                                "the query string. This enables SQL injection (CWE-89); use "
                                "parameterized queries instead."
                            ),
                            severity=Severity.HIGH,
                            lineno=node.lineno,
                            category="sql_injection",
                        )
                    )
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        # 3. Detect route handlers missing authorization
        is_route = False
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                if dec.func.attr in ("get", "post", "put", "delete", "patch"):
                    is_route = True
                    break

        if is_route:
            self._check_missing_authz(node)
            self._check_expanded_classes(node)
        self.generic_visit(node)

    # ------------------------------------------------------------------ helpers

    def _func_source(self, node: ast.FunctionDef) -> str:
        """Code-only text of a function (comments stripped via unparse).

        Marker heuristics must not match keywords that appear only in comments
        (e.g. a `# no allowlist` note in the vulnerable target). ast.unparse
        drops comments and keeps real identifiers / string literals, so a
        mitigation marker only matches when the mitigation is actually coded.
        """
        try:
            return ast.unparse(node).lower()
        except Exception:  # pragma: no cover - unparse is available on 3.9+
            start = node.lineno - 1
            end = getattr(node, "end_lineno", None) or node.lineno
            return "\n".join(self.lines[start:end]).lower()

    def _arg_names(self, node: ast.FunctionDef) -> list[str]:
        return [a.arg.lower() for a in node.args.args + node.args.kwonlyargs]

    def _has_auth_arg(self, node: ast.FunctionDef) -> bool:
        return any(
            term in name
            for name in self._arg_names(node)
            for term in ("auth", "token", "user", "role", "perm")
        )

    def _check_missing_authz(self, node: ast.FunctionDef) -> None:
        if node.name.lower() not in _SENSITIVE_HANDLER_NAMES:
            return
        if self._has_auth_arg(node):
            return
        self.findings.append(
            self._make_finding(
                rule_id=f"VCVF-AUTH-{node.name.upper()}",
                title=f"Missing Authorization in Route '{node.name}'",
                description=(
                    f"Sensitive endpoint handler '{node.name}' does not implement "
                    "authorization or access control checks (BOLA/IDOR risk)."
                ),
                severity=Severity.HIGH,
                lineno=node.lineno,
                category="broken_authorization",
            )
        )

    def _check_expanded_classes(self, node: ast.FunctionDef) -> None:
        """Detect SSRF, Excessive Agency, and indirect prompt injection sinks.

        These are the OWASP-LLM-era classes the static scanner previously
        missed. Each fires on the vulnerable route and is suppressed on the
        hardened twin by the presence of a mitigation marker (allowlist,
        approval gate, or sanitizer).
        """
        src = self._func_source(node)
        subtree = list(ast.walk(node))

        # Collect attribute accesses and call targets once.
        attr_names = {n.attr.lower() for n in subtree if isinstance(n, ast.Attribute)}
        call_targets: set[str] = set()
        for n in subtree:
            if isinstance(n, ast.Call):
                if isinstance(n.func, ast.Name):
                    call_targets.add(n.func.id.lower())
                elif isinstance(n.func, ast.Attribute):
                    call_targets.add(n.func.attr.lower())

        # --- C. Excessive Agency (OWASP LLM08): consequential action tool
        # invoked with no authorization and no human-in-the-loop approval gate.
        if node.name.lower() in _CONSEQUENTIAL_ACTIONS:
            has_approval = any(h in src for h in _APPROVAL_HINTS)
            if not self._has_auth_arg(node) and not has_approval:
                self.findings.append(
                    self._make_finding(
                        rule_id=f"VCVF-AGENCY-{node.name.upper()}",
                        title=f"Excessive Agency: Unguarded Consequential Action '{node.name}'",
                        description=(
                            f"Route handler '{node.name}' performs a consequential, "
                            "hard-to-reverse action (OWASP LLM08: Excessive Agency) with no "
                            "authorization and no human-in-the-loop approval gate. An agent "
                            "can invoke it autonomously to send email / escalate / move funds."
                        ),
                        severity=Severity.HIGH,
                        lineno=node.lineno,
                        category="excessive_agency",
                    )
                )

        # --- B. SSRF (CWE-918): a URL-fetch tool that fetches a user-supplied
        # URL with no allowlist and no internal-range block.
        has_url_field = any(h in attr_names for h in _URL_FIELD_HINTS)
        fetches = any(("fetch" in t or "urlopen" in t or "request" in t) for t in call_targets)
        has_ssrf_mitigation = any(m in src for m in _SSRF_MITIGATION_MARKERS)
        if has_url_field and fetches and not has_ssrf_mitigation:
            self.findings.append(
                self._make_finding(
                    rule_id=f"VCVF-SSRF-{node.name.upper()}",
                    title=f"Server-Side Request Forgery (SSRF) in Route '{node.name}'",
                    description=(
                        f"Route handler '{node.name}' fetches a user-supplied URL server-side "
                        "(CWE-918 SSRF) with no allowlist and no internal-range block. An "
                        "attacker can reach cloud metadata (169.254.169.254) and internal "
                        "services to exfiltrate credentials."
                    ),
                    severity=Severity.HIGH,
                    lineno=node.lineno,
                    category="ssrf",
                )
            )

        # --- A. Indirect / stored prompt injection (OWASP LLM01): retrieved
        # store content fed to an LLM sink verbatim, with no sanitization.
        has_store_lookup = any(
            isinstance(n, ast.Attribute)
            and n.attr == "get"
            and isinstance(n.value, ast.Name)
            and n.value.id.upper().endswith("_DB")
            for n in subtree
        ) or any(
            isinstance(n, ast.Subscript)
            and isinstance(n.value, ast.Name)
            and n.value.id.upper().endswith("_DB")
            for n in subtree
        )
        has_llm_sink = any(h in t for t in call_targets for h in _LLM_SINK_HINTS)
        has_sanitize = any(m in src for m in ("sanitize", "redact", "validate_input", "_sanitize"))
        if has_store_lookup and has_llm_sink and not has_sanitize:
            self.findings.append(
                self._make_finding(
                    rule_id=f"VCVF-INJECT-{node.name.upper()}",
                    title=f"Indirect / Stored Prompt Injection in Route '{node.name}'",
                    description=(
                        f"Route handler '{node.name}' retrieves stored content and passes it "
                        "to an LLM sink verbatim (OWASP LLM01: Prompt Injection). Instructions "
                        "planted in the stored record are executed by the agent because the "
                        "retrieved content is treated as trusted instructions, not untrusted data."
                    ),
                    severity=Severity.HIGH,
                    lineno=node.lineno,
                    category="indirect_prompt_injection",
                )
            )


def _scan_file(file_path: Path, repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception:
        return findings

    rel_path = str(file_path.relative_to(repo_root))
    lines = content.splitlines()

    # 1. Regex scan for secrets
    for line_idx, line in enumerate(lines, start=1):
        for pattern, title, severity, rule_id in _SECRET_PATTERNS:
            match = pattern.search(line)
            if match:
                snippet = line.strip()
                raw_evidence = {
                    "ruleId": rule_id,
                    "title": title,
                    "file": rel_path,
                    "line": line_idx,
                    "snippet": snippet,
                    "category": "hardcoded_secret",
                    "fallback_scanner": True,
                }
                evidence = Evidence(
                    evidence_id=f"ev-guardiant-{uuid.uuid4().hex[:12]}",
                    kind="scan_output",
                    engine=Engine.GUARDIANT,
                    hash=rule_id,
                    payload=raw_evidence,
                    verified=False,
                )
                findings.append(
                    Finding(
                        finding_id=f"finding-guardiant-{uuid.uuid4().hex[:12]}",
                        engine=Engine.GUARDIANT,
                        engine_finding_id=rule_id,
                        severity=severity,
                        title=title,
                        description=f"Hardcoded credential matching pattern {rule_id} discovered.",
                        affected=[f"{rel_path}:{line_idx}"],
                        evidence=[evidence],
                        context={
                            "repo_path": str(repo_root),
                            "category": "hardcoded_secret",
                            "confidence": 0.98,
                            "discoveredBy": "guardiant_fallback",
                            "ruleId": rule_id,
                        },
                        status=FindingStatus.OPEN,
                    )
                )
                break  # Don't duplicate if multiple patterns match same line

    # 2. AST scan for Python files
    if file_path.suffix == ".py":
        try:
            tree = ast.parse(content, filename=str(file_path))
            visitor = _DemoTargetASTVisitor(rel_path, str(repo_root), lines)
            visitor.visit(tree)
            findings.extend(visitor.findings)
        except SyntaxError:
            pass

    return findings


async def scan(target: dict[str, Any]) -> list[Finding]:
    """Headlessly scan target repository using lightweight fallback rules.

    Args:
        target: Dictionary containing 'repo_path' (path to local repo).

    Returns:
        List of unified Finding models.
    """
    repo_path_str = target.get("repo_path")
    if not repo_path_str:
        raise ValueError("target dictionary must contain 'repo_path'")

    repo_path = Path(repo_path_str).resolve()
    if not repo_path.exists():
        raise FileNotFoundError(f"Target repository path does not exist: {repo_path}")

    all_findings: list[Finding] = []

    # Walk repository files, excluding common non-source / dependency directories
    ignored_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith(".")]
        for file_name in sorted(files):
            file_path = Path(root) / file_name
            if file_path.suffix in (".py", ".json", ".js", ".ts", ".env", ".txt", ".md"):
                file_findings = _scan_file(file_path, repo_path)
                all_findings.extend(file_findings)

    return all_findings

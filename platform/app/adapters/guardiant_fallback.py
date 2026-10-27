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

from app.runtime.executor import isolated

# Ensure platform directory is on sys.path for schema imports
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity

# Placeholder / template values that look like a secret assignment but are not
# a real hardcoded credential (env-var indirection, doc examples, obvious
# fill-me-in tokens). These keep the safe lookalikes from tripping a finding.
# Precision fixes (external-validation corpus, 2026-10-12): the corpus's 62
# secret FPs were doc placeholders (sk-xxx, sk-...), test fixtures
# (sk_test3, explicit-key), example names (my-secret-key, YourApiKey,
# SUPABASE_PUBLIC_API_KEY) and commented-out config lines. The guard now
# covers those shapes explicitly. A value ending in "key" alone is not a
# placeholder; retain key labels / env names without excluding passphrases.
_SECRET_PLACEHOLDER_RE = re.compile(
    r"""^(?:
        your[_-]? | example | changeme$ | placeholder | dummy | sample |
        <.*> | \$\{.*\} | \{\{.*\}\} | os\.environ | process\.env |
        xxx+ | \.\.\. | \.\.+ | none$ | null$ | true$ | false$ |
        test | redacted | fixme | todo | tbd |
        my[_-] | fake | stub | mock | dummy |
        sk-?(?:xxx|test|\.\.\.)[a-z0-9_-]* $ |
        (?:api|secret|private|access|public|anon|explicit)[_-]?key$ |
        (?-i:[A-Z][A-Z0-9_]*KEY)$ |
        [a-z0-9_]*example[a-z0-9_]*$
    )""",
    re.IGNORECASE | re.VERBOSE,
)

# High-signal markers that the LINE is not a live credential: it lives in a
# test fixture, a doc/comment, or the identifier self-describes as public or
# example. Verified FP classes from the external-validation corpus.
_SECRET_FP_LINE_MARKERS = (
    "test_api_key", "test_key", "api_key_test", "key_test",
    "_test_", "fixture", "example", "sample_key", "placeholder",
    "public_api_key", "public_key", "anon_key", "dummy", "fake",
    "self-signed", "selfsigned", "mock_",
)
_SECRET_COMMENT_RE = re.compile(r"^\s*(#|//|/\*|\*|<!--|--\s)")

def _shannon_entropy(s: str) -> float:
    import math
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())

# Regex patterns for detecting hardcoded API keys and secrets.
#
# Two families, so we are not limited to `api_key = "..."` and `sk-...`:
#   1. NAME-CONTEXT: an assignment to a secret-ish identifier (password, token,
#      secret, private_key, client_secret, ...) with a quoted literal value.
#      The captured value is passed through _SECRET_PLACEHOLDER_RE so env
#      indirection and doc examples do not fire.
#   2. HIGH-SIGNAL PREFIXES: provider key shapes that are secrets regardless of
#      the surrounding identifier (sk-, AWS AKIA, GitHub gh*_, Google AIza,
#      Slack xox*-, and PEM private-key blocks).
_SECRET_NAME_RE = re.compile(
    r"""(?ix)
    (?:
        (?P<subscript>\[)\s*(?P<key_quote>['"])
        (?:[a-z_]\w*[_-])?
    )?
    (?P<name>
        password | passwd | pwd |
        secret(?:[_-]?key)? | client[_-]?secret |
        api[_-]?key | access[_-]?key | secret[_-]?access[_-]?key |
        private[_-]?key |
        (?:auth|access|refresh|session|bearer)[_-]?token | token |
        credential
    )
    (?(subscript)(?P=key_quote)\s*\])
    \s*[:=]\s*
    (?P<value_quote>['"])(?P<val>[^'"\s]{6,})(?P=value_quote)
    """
)

_SECRET_PATTERNS = [
    (
        re.compile(r"""['"](sk-[a-zA-Z0-9_\-]{20,})['"]"""),
        "Hardcoded OpenAI Secret Key",
        Severity.HIGH,
        "VCVF-SEC-002",
    ),
    (
        re.compile(r"""(AKIA[0-9A-Z]{16})"""),
        "Hardcoded AWS Access Key ID",
        Severity.HIGH,
        "VCVF-SEC-003",
    ),
    (
        re.compile(r"""(gh[pousr]_[A-Za-z0-9]{20,})"""),
        "Hardcoded GitHub Token",
        Severity.HIGH,
        "VCVF-SEC-004",
    ),
    (
        re.compile(r"""(AIza[0-9A-Za-z_\-]{30,})"""),
        "Hardcoded Google API Key",
        Severity.HIGH,
        "VCVF-SEC-005",
    ),
    (
        re.compile(r"""(xox[baprs]-[0-9A-Za-z\-]{10,})"""),
        "Hardcoded Slack Token",
        Severity.HIGH,
        "VCVF-SEC-006",
    ),
    (
        re.compile(r"""-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"""),
        "Hardcoded Private Key Material",
        Severity.HIGH,
        "VCVF-SEC-007",
    ),
]


def _match_secret(
    line: str, *, allow_name_context: bool = True,
) -> tuple[str, Severity, str] | None:
    """Return (title, severity, rule_id) for a heuristic secret candidate.

    Name-context rules recognize bare/attribute names and quoted subscript
    keys assigned single-line string literals. Placeholder, comment, fixture,
    and test/doc guards run before accepting name-context values, which must
    have >=12 characters and >=3.0 bits/char of Shannon entropy. Recognized
    name-context placeholders cannot fall through to a provider-prefix hit.

    These are lexical heuristics, not proof of a usable credential: labels or
    development defaults can be false positives (including ordinary phrases
    ending in "key"). Short/low-entropy real secrets, multiline assignments,
    and runtime expressions can be missed. Provider-prefix patterns also run
    without a secret name or in test/doc files, subject to placeholder and
    line/comment guards above.
    """
    stripped = line.strip()
    # Suppress leading comments as a precision heuristic (corpus: migration
    # guides and commented-out client config), not proof they contain no key.
    if _SECRET_COMMENT_RE.match(stripped):
        return None
    lowered = stripped.lower()
    if any(m in lowered for m in _SECRET_FP_LINE_MARKERS):
        return None

    m = _SECRET_NAME_RE.search(line)
    if m:
        val = m.group("val").strip()
        if _SECRET_PLACEHOLDER_RE.match(val):
            return None
        if allow_name_context:
            # Keep the existing floor: the R4 key-suffix case already exceeds
            # 3.0 bits/char, so accepting it needs no entropy relaxation.
            if len(val) < 12 or _shannon_entropy(val) < 3.0:
                return None
            return (
                "Hardcoded Secret / Credential",
                Severity.HIGH,
                "VCVF-SEC-001",
            )
    for pattern, title, severity, rule_id in _SECRET_PATTERNS:
        if pattern.search(line):
            return (title, severity, rule_id)
    return None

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


def _expr_is_static(node: ast.AST | None) -> bool:
    """True when an expression is a compile-time constant with no external input.

    A literal, or a container/concatenation/format-string built only from other
    static expressions, is static. Anything that reaches a name, attribute,
    call, subscript, splat, or an f-string interpolation is treated as
    potentially attacker-influenced (dynamic).
    """
    if node is None:
        return True
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return all(_expr_is_static(e) for e in node.elts)
    if isinstance(node, ast.JoinedStr):  # f-string
        return all(_expr_is_static(v) for v in node.values)
    if isinstance(node, ast.FormattedValue):
        return False  # an interpolated {value} is dynamic by definition
    if isinstance(node, ast.BinOp):
        return _expr_is_static(node.left) and _expr_is_static(node.right)
    return False


def _call_command_is_dynamic(node: ast.Call) -> bool:
    """True when a subprocess/system call's command embeds non-constant input.

    Only the command-carrying arguments are inspected (positional args plus the
    ``args``/``cmd``/``command`` keyword). A fully constant command such as
    ``subprocess.run(["df", "-h"])`` is NOT flagged; a command that splices a
    variable, f-string, or concatenation IS.
    """
    candidates: list[ast.AST] = list(node.args)
    for kw in node.keywords:
        if kw.arg in ("args", "cmd", "command"):
            candidates.append(kw.value)
    if not candidates:
        return False
    return any(not _expr_is_static(c) for c in candidates)


class _DemoTargetASTVisitor(ast.NodeVisitor):
    def __init__(self, rel_path: str, repo_path: str, lines: list[str]):
        self.rel_path = rel_path
        self.repo_path = repo_path
        self.lines = lines
        self.findings: list[Finding] = []
        self._sqli_lines: set[int] = set()
        self._func_stack: list[ast.FunctionDef] = []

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
            evidence_kind="static_analysis",
            status=FindingStatus.OPEN,
        )

    def visit_Call(self, node: ast.Call):
        # 1. Detect eval() or exec() calls.
        # Severity calibration (corpus, 2026-10-12): eval/exec is critical when
        # the argument is non-static (attacker-influence plausible); a static
        # literal argument is a code smell, not an exposure — downgrade to low
        # and flag it as by-design-capable so verification can classify it.
        if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
            arg = node.args[0] if node.args else None
            dynamic = not _expr_is_static(arg)
            self.findings.append(
                self._make_finding(
                    rule_id="VCVF-CODE-001",
                    title=f"Arbitrary Code Execution via {node.func.id}()",
                    description=(
                        f"Direct invocation of {node.func.id}() on potentially untrusted input "
                        "enables arbitrary code execution."
                        + ("" if dynamic else
                           " NOTE: argument is a compile-time constant here; treat as "
                           "by-design capability, not an unauthenticated exposure.")
                    ),
                    severity=Severity.CRITICAL if dynamic else Severity.LOW,
                    lineno=node.lineno,
                    category="code_execution",
                )
            )
        # 2. Detect command injection: subprocess.* / os.system / os.popen where
        #    the command embeds non-constant (potentially user-controlled) input.
        #    A constant command such as subprocess.run(["df","-h"]) is NOT flagged
        #    — that constant-arg case was the historical false positive.
        elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and (
            node.func.value.id == "subprocess"
            or (node.func.value.id == "os" and node.func.attr in ("system", "popen"))
        ):
            shell_true = any(
                kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                for kw in node.keywords
            )
            if _call_command_is_dynamic(node):
                sev = Severity.CRITICAL if shell_true else Severity.HIGH
                self.findings.append(
                    self._make_finding(
                        rule_id="VCVF-CMD-001",
                        title="Command Injection via Dynamic Subprocess / System Command",
                        description=(
                            "A system command is executed with non-constant input spliced into "
                            "the command"
                            + (" and shell=True" if shell_true else "")
                            + ". Untrusted values can inject arbitrary commands (CWE-78); pass an "
                            "argument list without a shell and never concatenate user input."
                        ),
                        severity=sev,
                        lineno=node.lineno,
                        category="command_injection",
                    )
                )
        # 3. Detect insecure deserialization of untrusted data (pickle/marshal).
        # Severity calibration (corpus, 2026-10-12): critical when the argument
        # is non-static; a static/local-file constant is HIGH (real pattern,
        # local threat model) — matches the corpus verdict for autogen's
        # experimental memory bank.
        elif isinstance(node.func, ast.Attribute) and node.func.attr in ("load", "loads") and (
            isinstance(node.func.value, ast.Name)
            and node.func.value.id in ("pickle", "cpickle", "cPickle", "_pickle", "marshal")
        ):
            arg = node.args[0] if node.args else None
            dynamic = not _expr_is_static(arg)
            self.findings.append(
                self._make_finding(
                    rule_id="VCVF-DESER-001",
                    title=f"Insecure Deserialization via {node.func.value.id}.{node.func.attr}()",
                    description=(
                        "Deserializing data with pickle/marshal executes arbitrary code if the "
                        "input is attacker-controlled (CWE-502). Use a safe format such as JSON, "
                        "or verify/\u200bsign the payload before loading."
                        + ("" if dynamic else
                           " NOTE: argument is static/local here; exposure is bounded to the "
                           "local file threat model.")
                    ),
                    severity=Severity.CRITICAL if dynamic else Severity.HIGH,
                    lineno=node.lineno,
                    category="insecure_deserialization",
                )
            )
        # 4. Detect path traversal: a file is opened with a dynamic path and the
        #    enclosing function shows no path-sanitization marker.
        else:
            self._check_path_traversal(node)
        self.generic_visit(node)

    _PATH_SINKS = {"open"}
    _PATH_ATTR_SINKS = {"send_file", "send_from_directory", "read_text", "read_bytes"}
    _PATH_SANITIZERS = (
        "basename", "secure_filename", "realpath", "abspath", "safe_join",
        "_is_safe", "is_safe_path", "commonpath", "resolve()", "startswith",
    )
    # Identifiers whose value derives from the module's own location, not from
    # any external input (corpus: `open(Path(__file__).parent / "prompt.txt")`
    # in langgraph examples). Reading resources shipped next to the code is
    # not attacker-reachable.
    _PATH_STATIC_SOURCES = ("__file__", "_MEIPASS", "sys.prefix", "importlib.resources")

    @staticmethod
    def _is_test_path(rel_path: str) -> bool:
        """Test files exercise sinks with synthetic paths by design (corpus:
        3/5 sampled path-traversal FPs lived in tests). Their sinks are not
        attacker-reachable deployment surface."""
        lowered = rel_path.lower()
        return (
            "/tests/" in lowered or lowered.startswith("tests/")
            or "/test/" in lowered or lowered.startswith("test/")
            or "/conftest" in lowered
            or lowered.startswith("test_") or "_test." in lowered
            or lowered.endswith("_test.py")
        )

    def _source_is_attacker_controlled(self, node: ast.AST) -> bool:
        """True when the path argument's identifiers plausibly carry external
        input. Conservative: any unknown Name counts as potentially tainted,
        but module-static sources (e.g. __file__) do not."""
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and sub.id in ("__file__",):
                return False
            if isinstance(sub, ast.Attribute):
                dotted = ast.dump(sub)
                if any(src in dotted for src in self._PATH_STATIC_SOURCES):
                    return False
        return True

    def _check_path_traversal(self, node: ast.Call) -> None:
        is_open = isinstance(node.func, ast.Name) and node.func.id in self._PATH_SINKS
        is_attr_sink = isinstance(node.func, ast.Attribute) and node.func.attr in self._PATH_ATTR_SINKS
        if not (is_open or is_attr_sink):
            return
        path_arg = node.args[0] if node.args else None
        if path_arg is None or _expr_is_static(path_arg):
            return
        # Suppress when the enclosing function sanitizes paths.
        if self._func_stack:
            src = self._func_source(self._func_stack[-1])
            if any(m in src for m in self._PATH_SANITIZERS):
                return
        # Suppress when the path derives from module-static sources.
        if not self._source_is_attacker_controlled(path_arg):
            return
        # Suppress test fixtures entirely (corpus-verified FP class).
        if self._is_test_path(self.rel_path):
            return
        self.findings.append(
            self._make_finding(
                rule_id="VCVF-PATH-001",
                title="Path Traversal via Unsanitized File Path",
                description=(
                    "A file path built from non-constant input is passed to a file sink with no "
                    "sanitization (CWE-22). An attacker can use '../' to read or write files "
                    "outside the intended directory; normalize and confine the path first."
                ),
                severity=Severity.HIGH,
                lineno=node.lineno,
                category="path_traversal",
            )
        )

    def visit_BinOp(self, node: ast.BinOp):
        # 4. Detect SQL query built via string concatenation (CWE-89 SQL injection).
        #    Flags `"... SELECT ... WHERE ... = '" + var` style sinks where an SQL
        #    string literal is concatenated with a non-literal (untrusted) value.
        # Precision fix (corpus, langgraph checkpoint-postgres base.py:271):
        # structural joins like ", ".join(cols) build a SELECT from *loop
        # indices* with values parameterized downstream — safe. Suppress when
        # the concatenated non-literal is a join()/format() structural call
        # whose pieces are literals/loop variables, i.e. no string is
        # interpolated INTO a literal fragment's value position.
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
                    # Structural-assembly detection: a join()/format() call
                    # building the query's SHAPE (corpus: ", ".join(cols) with
                    # parameterized values) is downgraded — the engine cannot
                    # prove what flows into it, so it reports honestly at
                    # medium with an unverified-dataflow note instead of
                    # asserting high-confidence injection.
                    structural = any(
                        isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Attribute)
                        and n.func.attr in ("join", "format")
                        for n in ast.walk(node)
                    )
                    self.findings.append(
                        self._make_finding(
                            rule_id="VCVF-SQLI-001",
                            title="SQL Injection via String Concatenation",
                            description=(
                                "A SQL query is assembled by concatenating untrusted input into "
                                "the query string. This enables SQL injection (CWE-89); use "
                                "parameterized queries instead."
                                + ("" if not structural else
                                   " NOTE: the concatenated value is a structural join/format "
                                   "expression; dataflow into value positions is not proven — "
                                   "verify whether inputs are attacker-controlled.")
                            ),
                            severity=Severity.MEDIUM if structural else Severity.HIGH,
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
        self._func_stack.append(node)
        self.generic_visit(node)
        self._func_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        # async def handlers must be analysed identically to sync ones.
        self.visit_FunctionDef(node)  # type: ignore[arg-type]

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


def _build_finding(
    rule_id: str,
    title: str,
    description: str,
    severity: Severity,
    rel_path: str,
    lineno: int,
    category: str,
    repo_root: str,
    snippet: str,
) -> Finding:
    """Assemble a static-analysis Finding for a regex-detected (non-AST) hit."""
    raw_evidence = {
        "ruleId": rule_id,
        "title": title,
        "file": rel_path,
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
        affected=[f"{rel_path}:{lineno}"],
        evidence=[evidence],
        context={
            "repo_path": repo_root,
            "category": category,
            "confidence": 0.9,
            "discoveredBy": "guardiant_fallback",
            "ruleId": rule_id,
        },
        evidence_kind="static_analysis",
        status=FindingStatus.OPEN,
    )


_JS_EVAL_RE = re.compile(r"\beval\s*\(")
_JS_NEW_FUNCTION_RE = re.compile(r"\bnew\s+Function\s*\(")
_JS_EXECSYNC_RE = re.compile(r"\bexecSync\s*\(")
_JS_EXEC_RE = re.compile(r"\.exec\s*\(")

_PHP_COMMAND_RE = re.compile(
    r"\b(?:shell_exec|system|exec|passthru|popen)\s*\(", re.IGNORECASE
)
_PHP_SQL_SINK_RE = re.compile(
    r"(?:\bmysqli_query\b|->\s*query\b|\bquery\b)\s*\(", re.IGNORECASE
)
_PHP_SQL_TEXT_RE = re.compile(
    r"\b(?:select|insert|update|delete)\b", re.IGNORECASE
)
_PHP_DOUBLE_QUOTED_DYNAMIC_SQL_RE = re.compile(
    r'"(?:\\.|[^"\\])*?\$[A-Za-z_]\w*'
)
_PHP_CONCAT_DYNAMIC_SQL_RE = re.compile(
    r"(?:['\"](?:\\.|[^'\"\\])*['\"]\s*\.\s*\$[A-Za-z_]\w*"
    r"|\$[A-Za-z_]\w*\s*\.\s*['\"])",
)
_PHP_REQUEST_RE = re.compile(r"\$_(?:GET|POST|REQUEST|COOKIE)\b")
_PHP_INCLUDE_RE = re.compile(
    r"\b(?:include|include_once|require|require_once)\b", re.IGNORECASE
)
_PHP_FILE_SOURCE_RE = re.compile(
    r"\$(?P<name>file|filename|path|page|template|include|view|name)\w*\s*=\s*"
    r"\$_(?:GET|POST|REQUEST|COOKIE)\b",
    re.IGNORECASE,
)
_PHP_SECRET_ASSIGN_RE = re.compile(
    r"""(?ix)
    (?:
        \$[A-Za-z_]\w*\s*\[\s*['"][^'"]*(?:pass|pwd|secret|token|key)[^'"]*['"]\s*\]
        |
        \$?[A-Za-z_]\w*(?:pass|pwd|secret|token|key)[A-Za-z0-9_]*
    )
    \s*=\s*(?P<rhs>.+)
    """
)
_PHP_LITERAL_RHS_RE = re.compile(
    r"(?:^|\?:)\s*(['\"])(?P<value>[^'\"\r\n]*)\1"
)


def _scan_js(rel_path: str, lines: list[str], repo_root: str) -> list[Finding]:
    """Lightweight, function-local JS/TS dataflow; not a JavaScript parser.

    Track request properties through assignments, concatenation and simple
    template interpolation. Keep path taint separate: basename is not a SQL
    or shell sanitizer. Only the SQL/path/command argument is a sink, not bound
    parameters, file contents or shell-free argv. Report actual sink lines.

    SQL helper parameters are *potential* external inputs (lower confidence),
    allowing data-access modules without req objects to be scanned. This can
    flag helpers called only with trusted values. There is no call graph,
    branch/loop fixpoint, destructuring propagation or general JS grammar;
    validation in another function, aliases of APIs and nested templates may
    cause false positives/negatives. Findings remain unverified heuristics.
    """
    # Tokens retain source lines, while comments and quoted examples cannot
    # masquerade as calls. Keeping literals whole also handles URLs and braces.
    lexer = re.compile(
        r"(?P<skip>\s+|//[^\n]*|/\*[\s\S]*?\*/)"
        r"|(?:'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|`(?:\\.|[^`\\])*`)"
        r"|[$A-Za-z_][$\w]*|===|!==|=>|\+=|==|!=|&&|\|\||\?\?|\?\.|.",
        re.DOTALL,
    )

    def tokenize(source: str) -> tuple[list[str], list[int]]:
        words, locations = [], []
        line = 1
        for match in lexer.finditer(source):
            text = match.group()
            if match.lastgroup != "skip":
                words.append(text)
                locations.append(line)
            line += text.count("\n")
        return words, locations

    words, locations = tokenize("\n".join(lines))
    pairs: dict[int, int] = {}
    stack: list[int] = []
    for pos, word in enumerate(words):
        if word in ("(", "[", "{"):
            stack.append(pos)
        elif word in (")", "]", "}") and stack:
            start = stack[-1]
            if words[start] == {")": "(", "]": "[", "}": "{"}[word]:
                stack.pop()
                pairs[start], pairs[pos] = pos, start

    def arguments(start: int, end: int) -> list[tuple[int, int]]:
        """Split only at top-level commas, including multiline arguments."""
        result = []
        left = pos = start
        while pos < end:
            if words[pos] == ",":
                result.append((left, pos))
                left = pos + 1
            elif words[pos] in ("(", "[", "{") and pos in pairs:
                pos = pairs[pos]
            pos += 1
        if left < end:
            result.append((left, end))
        return result

    # Facts: request taint, unsanitized path taint, possible SQL input, built SQL.
    clean = (False, False, False, False)
    scopes: list[dict[str, tuple[bool, bool, bool, bool]]] = [{}]

    def value(expr: list[str], depth: int = 0) -> tuple[bool, bool, bool, bool]:
        facts = [False, False, False, False]
        pos = 0
        while pos < len(expr):
            word = expr[pos]
            part = clean
            if word.startswith("`"):
                # Simple ${expression}, not arbitrary nested template grammar.
                if depth < 12:
                    for match in re.finditer(r"(?<!\\)\$\{([^{}]*)\}", word):
                        inner = value(tokenize(match.group(1))[0], depth + 1)
                        part = tuple(a or b for a, b in zip(part, inner))
                part = (part[0], part[1], part[2], part[2] or part[3])
            elif word.startswith(("'", '"')):
                pass
            elif expr[pos:pos + 4] == ["path", ".", "basename", "("]:
                end, nesting = pos + 4, 1
                while end < len(expr) and nesting:
                    nesting += (expr[end] == "(") - (expr[end] == ")")
                    end += 1
                if depth < 12:
                    inner = value(expr[pos + 4:end - 1], depth + 1)
                    part = (inner[0], False, inner[2], inner[3])
                pos = end - 1
            elif (expr[pos:pos + 2] == ["req", "."] and pos + 2 < len(expr)
                  and expr[pos + 2] in {"query", "body", "params", "cookies"}):
                part = (True, True, True, False)
            elif pos == 0 or expr[pos - 1] not in (".", "?."):
                part = scopes[-1].get(word, clean)
            facts = [a or b for a, b in zip(facts, part)]
            pos += 1
        facts[3] |= facts[2] and any(op in expr for op in ("+", "+="))
        return tuple(facts)

    # Recognize child_process bindings, rather than every object's .exec().
    command_names: dict[str, str] = {}
    command_objects: set[str] = set()
    code = " ".join(words)
    bindings = []
    for match in re.finditer(
        r"\b(?:const|let|var)\s+(\{[^{}]*\}|[$\w]+)\s*=\s*require\s*\(\s*"
        r"(['\"])(?:node:)?child_process\2\s*\)", code,
    ):
        bindings.append(match.group(1))
    for match in re.finditer(
        r"\bimport\s+([^;]+?)\s+from\s*(['\"])(?:node:)?child_process\2", code,
    ):
        bindings.append(match.group(1))
    for binding in bindings:
        if binding.startswith("{"):
            for item in binding.strip("{} ").split(","):
                match = re.fullmatch(
                    r"\s*(exec|execSync|spawn|execFile)(?:\s*(?::|as)\s*([$\w]+))?\s*",
                    item,
                )
                if match:
                    command_names[match.group(2) or match.group(1)] = match.group(1)
        else:
            command_objects.add(binding.removeprefix("* as ").strip())

    # A scope is a function/route-handler range, NOT each object-literal brace.
    # Nested callbacks inherit outer facts, and their locals cannot leak back.
    functions: dict[int, list[str]] = {}
    for pos, word in enumerate(words):
        start = end = -1
        body = -1
        if word == "function":
            start = pos + 1
            if start < len(words) and words[start] == "*":
                start += 1
            if start < len(words) and words[start] != "(":
                start += 1
            if start in pairs and words[start] == "(":
                end = pairs[start]
                body = end + 1
        elif word == "=>" and pos:
            body = pos + 1
            if words[pos - 1] == ")" and pos - 1 in pairs:
                start, end = pairs[pos - 1], pos - 1
            else:
                start, end = pos - 2, pos
        if 0 <= body < len(words) and words[body] == "{" and body in pairs:
            functions[body] = [
                words[left] for left, _ in arguments(start + 1, end)
                if re.fullmatch(r"[$A-Za-z_][$\w]*", words[left])
            ]

    def assignment_end(start: int) -> int:
        pos = start
        continuation = {"=", "+", "+=", "||", "&&", "??", "?", ":", ".", "?."}
        while pos < len(words):
            if words[pos] in (";", ",", "}", ")"):
                break
            if (pos > start and locations[pos] > locations[pos - 1]
                    and words[pos - 1] not in continuation
                    and words[pos] not in continuation):
                break
            if words[pos] in ("(", "[", "{") and pos in pairs:
                pos = pairs[pos]
            pos += 1
        return pos

    findings: list[Finding] = []
    seen: set[tuple[str, int]] = set()

    def report(rule: str, title: str, description: str, category: str,
               pos: int, *, parameter_only: bool = False) -> None:
        lineno = locations[pos]
        if (rule, lineno) in seen:
            return
        seen.add((rule, lineno))
        finding = _build_finding(
            rule, title, description,
            Severity.CRITICAL if rule == "VCVF-JS-EVAL-001" else Severity.HIGH,
            rel_path, lineno, category, repo_root, lines[lineno - 1].strip(),
        )
        if parameter_only:
            finding.context["confidence"] = 0.75
            finding.context["taint_scope"] = "function_parameter_heuristic"
        findings.append(finding)

    scope_ends: list[int] = []
    for pos, word in enumerate(words):
        if scope_ends and pos == scope_ends[-1]:
            scope_ends.pop()
            scopes.pop()
        if pos in functions:
            local = scopes[-1].copy()
            for name in functions[pos]:
                local[name] = (False, False, name not in {"req", "res", "next"}, False)
            scopes.append(local)
            scope_ends.append(pairs[pos])
        if (word in ("=", "+=") and pos > 0
                and re.fullmatch(r"[$A-Za-z_][$\w]*", words[pos - 1])
                and (pos < 2 or words[pos - 2] not in (".", "?."))):
            expr = words[pos + 1:assignment_end(pos + 1)]
            if word == "+=":
                expr = [words[pos - 1], "+"] + expr
            scopes[-1][words[pos - 1]] = value(expr)

        # Visit call openings in order, including nested/multiline calls.
        if not re.fullmatch(r"[$A-Za-z_][$\w]*", word):
            continue
        if pos and words[pos - 1] in (".", "?.", "function"):
            continue
        opening = pos + 1
        callee = [word]
        while opening + 1 < len(words) and words[opening] in (".", "?."):
            callee.append(words[opening + 1])
            opening += 2
        if opening not in pairs or words[opening] != "(":
            continue
        args = arguments(opening + 1, pairs[opening])
        first = value(words[args[0][0]:args[0][1]]) if args else clean
        if callee == ["eval"]:
            report("VCVF-JS-EVAL-001", "Arbitrary Code Execution via eval()",
                   "eval() executes its argument as code (CWE-95). Use JSON.parse or "
                   "an explicit dispatch table instead.", "code_execution", pos)
        elif callee == ["Function"] and pos and words[pos - 1] == "new":
            report("VCVF-JS-EVAL-002", "Dynamic Code Execution via new Function()",
                   "new Function(...) compiles a string into executable code (CWE-95). "
                   "Avoid constructing functions from runtime input.", "code_execution", pos)
        elif (callee[0] == "fs" and callee[-1] in {
                "readFile", "writeFile", "appendFile", "readFileSync", "writeFileSync",
                "appendFileSync"} and first[1]):
            report("VCVF-JS-PATH-001", "Path Traversal via request-controlled filesystem path",
                   "Request input reaches a filesystem path (CWE-22), possibly through "
                   "path.join(), which does not confine paths. Use basename or enforce "
                   "a resolved-path allowlist.", "path_traversal", pos)
        elif (len(callee) == 2 and callee[0] in {"pool", "mysql", "connection"}
                and callee[1] == "query" and first[2] and first[3]):
            report("VCVF-JS-SQL-001", "SQL Injection via dynamically constructed query",
                   "External input is concatenated or interpolated into SQL (CWE-89). "
                   "Bind values separately and allowlist identifiers; a parameter array "
                   "does not protect interpolated ORDER BY or other SQL fragments.",
                   "sql_injection", pos, parameter_only=not first[0])
        else:
            method = command_names.get(word) if len(callee) == 1 else None
            if len(callee) == 2 and callee[0] in command_objects:
                method = callee[1]
            shell = any(
                words[i].strip("'\"") == "shell" and words[i + 1:i + 3] == [":", "true"]
                for left, right in args[1:] for i in range(left, right - 2)
            )
            tainted = first[0]
            if method in {"spawn", "execFile"}:
                tainted = shell and any(value(words[left:right])[0] for left, right in args[:2])
            if method in {"exec", "execSync", "spawn", "execFile"} and tainted:
                report("VCVF-JS-CMD-001", "Command Injection via child_process shell execution",
                       "Request input reaches a shell command (CWE-78). Quoting within a "
                       "template literal does not prevent shell substitution. Use execFile "
                       "with a fixed executable, an argv array and no shell.",
                       "command_injection", pos)
    return findings


def _scan_php(rel_path: str, lines: list[str], repo_root: str) -> list[Finding]:
    """Scan PHP with deliberately shallow, line-level heuristic rules.

    This is not a PHP parser or taint engine: aliases, multiline expressions,
    and project-specific sanitizers can produce false negatives, while unusual
    wrappers or string formatting can produce false positives.  The rules
    therefore require high-signal request variables, dynamic concatenation, or
    secret-shaped configuration assignments and keep every result as a
    calibrated high-severity static-analysis finding.
    """
    findings: list[Finding] = []
    lowered_path = rel_path.lower()
    path_parts = {part.lower() for part in Path(rel_path).parts}
    in_test_or_doc = (
        "/tests/" in lowered_path or lowered_path.startswith(("tests/", "test/"))
        or "/test/" in lowered_path or lowered_path.endswith((".md", ".txt", ".rst"))
        or "/docs/" in lowered_path or lowered_path.startswith("docs/")
    )
    is_config_path = (
        "config" in path_parts
        or Path(rel_path).name.lower().startswith("config.")
        or lowered_path.endswith((".inc.php", ".inc.php.dist"))
    )

    in_block_comment = False
    for line_idx, raw in enumerate(lines, start=1):
        code = raw
        if in_block_comment:
            if "*/" not in code:
                continue
            code = code.split("*/", 1)[1]
            in_block_comment = False

        # Strip only PHP comments, preserving quoted strings well enough for
        # these line-level patterns.  Leading comment suppression mirrors the
        # existing fallback rules and avoids firing on documented examples.
        while "/*" in code:
            before, after = code.split("/*", 1)
            if "*/" not in after:
                code = before
                in_block_comment = True
                break
            code = before + after.split("*/", 1)[1]
        code = code.split("//", 1)[0]
        if not code.strip() or code.lstrip().startswith("#"):
            continue
        stripped = code.strip()

        command_match = _PHP_COMMAND_RE.search(code)
        if command_match:
            command_expr = code[command_match.end():]
            # escapeshellarg()/escapeshellcmd() are the intended safe twin.  A
            # remaining request variable or variable concatenation still fires,
            # so a partially escaped command is not treated as safe.
            unwrapped_expr = re.sub(
                r"\b(?:escapeshellarg|escapeshellcmd)\s*\([^()]*\)",
                "",
                command_expr,
                flags=re.IGNORECASE,
            )
            has_dynamic_command = bool(
                _PHP_REQUEST_RE.search(unwrapped_expr)
                or re.search(r"\.\s*\$[A-Za-z_]\w*", unwrapped_expr)
                or re.search(r"\$[A-Za-z_]\w*\s*\.", unwrapped_expr)
            )
            if has_dynamic_command:
                findings.append(_build_finding(
                    "VCVF-PHP-CMD-001",
                    "Command Injection via PHP shell execution",
                    "A shell execution sink receives request-controlled or concatenated input "
                    "(CWE-78). This regex heuristic can miss aliases and multiline flows, and "
                    "may flag custom escaping not recognized by the fallback.",
                    Severity.HIGH, rel_path, line_idx, "command_injection", repo_root, stripped,
                ))

        prepared_statement = re.search(
            r"\b(?:mysqli_)?prepare\s*\(|\b(?:mysqli_stmt_)?bind_param\s*\(",
            code,
            re.IGNORECASE,
        )
        dynamic_sql = bool(
            _PHP_SQL_TEXT_RE.search(code)
            and (
                _PHP_DOUBLE_QUOTED_DYNAMIC_SQL_RE.search(code)
                or _PHP_CONCAT_DYNAMIC_SQL_RE.search(code)
            )
            and not prepared_statement
        )
        if dynamic_sql and (_PHP_SQL_SINK_RE.search(code) or "=" in code):
            findings.append(_build_finding(
                "VCVF-PHP-SQL-001",
                "SQL Injection via PHP string-built query",
                "SQL text contains a PHP variable at a query sink or assignment (CWE-89). "
                "Prepared statements are excluded, but this line-level rule can flag safe "
                "custom query builders and cannot follow multiline aliases.",
                Severity.HIGH, rel_path, line_idx, "sql_injection", repo_root, stripped,
            ))

        include_match = _PHP_INCLUDE_RE.search(code)
        if include_match:
            include_expr = code[include_match.end():]
            has_dynamic_path = bool(
                _PHP_REQUEST_RE.search(include_expr)
                or re.search(r"\.\s*\$[A-Za-z_]\w*", include_expr)
                or re.search(r"\$[A-Za-z_]\w*\s*\.", include_expr)
            )
            if has_dynamic_path:
                findings.append(_build_finding(
                    "VCVF-PHP-PATH-001",
                    "Path Traversal via PHP file inclusion",
                    "include/require receives request-controlled or concatenated input (CWE-22). "
                    "The fallback cannot prove a custom allowlist or sanitizer and may flag "
                    "safe wrappers that are not visible on this line.",
                    Severity.HIGH, rel_path, line_idx, "path_traversal", repo_root, stripped,
                ))
        elif _PHP_FILE_SOURCE_RE.search(code):
            findings.append(_build_finding(
                "VCVF-PHP-PATH-001",
                "Path Traversal via request-controlled file path",
                "A file/path-like variable is assigned directly from a request superglobal. "
                "This source-side heuristic catches common cross-file include flows but can "
                "flag code that validates the value on a later line (CWE-22).",
                Severity.HIGH, rel_path, line_idx, "path_traversal", repo_root, stripped,
            ))

        if is_config_path and not in_test_or_doc:
            secret_match = _PHP_SECRET_ASSIGN_RE.search(code)
            if secret_match:
                literal_match = _PHP_LITERAL_RHS_RE.search(secret_match.group("rhs"))
                if literal_match:
                    value = literal_match.group("value").strip()
                    if (
                        value
                        and not _SECRET_PLACEHOLDER_RE.match(value)
                        and _match_secret(code, allow_name_context=True) is None
                    ):
                        findings.append(_build_finding(
                            "VCVF-PHP-SEC-001",
                            "Hardcoded Secret in PHP configuration",
                            "A password/secret/token/key-shaped PHP configuration assignment contains "
                            "a string literal. This intentionally broad heuristic can flag test or "
                            "development defaults and does not evaluate runtime configuration.",
                            Severity.HIGH, rel_path, line_idx, "hardcoded_secret", repo_root, stripped,
                        ))

    return findings


def _scan_file(file_path: Path, repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception:
        return findings

    rel_path = str(file_path.relative_to(repo_root))
    lines = content.splitlines()

    # Test/doc files: synthetic fixtures dominate the corpus's secret FPs.
    # Suppress the NAME-CONTEXT family there; provider-prefix shapes still
    # fire (a real sk-/AKIA/ghp_ key in a test is a genuine leak).
    lowered_path = rel_path.lower()
    _in_test_or_doc = (
        "/tests/" in lowered_path or lowered_path.startswith("tests/")
        or "/test/" in lowered_path or lowered_path.startswith("test/")
        or lowered_path.endswith((".md", ".txt", ".rst"))
        or "/docs/" in lowered_path or lowered_path.startswith("docs/")
    )

    # 1. Regex scan for secrets (one finding per line at most)
    for line_idx, line in enumerate(lines, start=1):
        hit = _match_secret(line, allow_name_context=not _in_test_or_doc)
        if hit is None:
            continue
        title, severity, rule_id = hit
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
                evidence_kind="static_analysis",
                status=FindingStatus.OPEN,
            )
        )

    # 2. AST scan for Python files
    if file_path.suffix == ".py":
        try:
            tree = ast.parse(content, filename=str(file_path))
            visitor = _DemoTargetASTVisitor(rel_path, str(repo_root), lines)
            visitor.visit(tree)
            findings.extend(visitor.findings)
        except SyntaxError:
            pass

    # 3. Regex scan for JS/TS arbitrary code execution (no JS parser available)
    if file_path.suffix in (".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs"):
        findings.extend(_scan_js(rel_path, lines, str(repo_root)))

    # 4. Regex scan for calibrated PHP command, SQLi, file-inclusion, and
    # configuration-secret heuristics (no PHP parser available).
    if file_path.suffix == ".php" or file_path.name.endswith(".inc.php.dist"):
        findings.extend(_scan_php(rel_path, lines, str(repo_root)))

    return findings


@isolated("guardiant_fallback", "scan")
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
            if file_path.suffix in (
                ".py", ".json", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs",
                ".env", ".txt", ".md", ".yaml", ".yml", ".pem", ".php", ".inc.php",
            ) or file_name.endswith(".inc.php.dist"):
                file_findings = _scan_file(file_path, repo_path)
                all_findings.extend(file_findings)

    return all_findings

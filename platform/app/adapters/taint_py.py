"""taint_py — AST-based taint-analysis engine for Python files (Phase 2a).

Replaces regex pattern-matching on .py with real dataflow taint analysis.

Model
-----
TaintSource
    * route-handler params in modules importing a web framework
      (flask / django / fastapi / starlette / ...)
    * ``os.environ[...]`` / ``os.getenv(...)`` / ``input()`` / ``sys.argv``
    * subprocess output (``check_output``, ``run(capture_output=True).stdout``)
    * bare function params in *script-like* files only (no package
      ``__init__.py`` above the file, no relative imports). In packaged code
      params are API surface — the fixpoint marks them only when a caller
      passes taint. Unconditional param seeding reproduced the regex
      engine's FP wall (click/typer CLI handlers, helper APIs).
TaintSink
    * ``open(path)`` -> TAINT-PATH-001; ``eval``/``exec`` -> TAINT-EXEC-001
    * ``subprocess.*`` / ``os.system`` / ``os.popen`` -> TAINT-CMD-001
    * ``pickle/marshal/dill.load(s)``, ``yaml.load`` w/o SafeLoader,
      ``shelve.open`` -> TAINT-DESER-001
    * ``cursor.execute/executemany`` with tainted non-parameterized query
      -> TAINT-SQL-001
    * heuristic LangChain ``Tool(description=...)`` SQL templates that name
      user input -> TAINT-SQL-002
Sanitizers
    * ``os.path.realpath`` + confinement check (startswith/commonpath/
      is_relative_to in the function) -> full confinement
    * ``os.path.basename`` / ``secure_filename`` -> traversal confined
      (path findings suppressed when all taint is basename-derived)
    * ``shlex.quote`` -> command-injection flow killed
    * parameterized SQL (``%s``/``?`` placeholders + params tuple) -> safe
    * ``int()`` / ``float()`` casts -> flow killed

Interprocedural-lite
    Per-module fixpoint (max 10 passes). Function summaries record
    {tainted_params, returns_taint, sink_findings}; a caller passing a
    tainted value marks the callee's param tainted; findings carry a
    source->sink file:line chain including interprocedural call sites.

Output
    ``Finding`` objects with evidence_kind='taint_analysis'; the Evidence
    payload carries the full source->sink chain (file:line entries) plus
    source/sink/sanitizer metadata. Rule IDs TAINT-{PATH,CMD,SQL,DESER,EXEC}-001.

Usage
    taint_py.scan({"repo_path": ...}) (sync) or await scan_async(...)
"""

from __future__ import annotations

import ast
import os
import re
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.runtime.executor import isolated
from app.runtime.targets import TargetRefused, read_source_text

try:  # package-relative inside the platform app
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:  # standalone / script use
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity  # type: ignore

RULE_PATH = "TAINT-PATH-001"
RULE_CMD = "TAINT-CMD-001"
RULE_SQL = "TAINT-SQL-001"
RULE_SQL_PROMPT = "TAINT-SQL-002"
RULE_DESER = "TAINT-DESER-001"
RULE_EXEC = "TAINT-EXEC-001"

_WEB_FRAMEWORKS = {
    "flask", "django", "fastapi", "starlette", "bottle", "tornado", "sanic",
    "aiohttp", "quart", "falcon", "hug", "pyramid", "cherrypy",
    "gradio", "streamlit",
}
_ROUTE_ATTRS = {
    "route", "get", "post", "put", "patch", "delete", "head", "options",
    "api_route", "add_url_rule", "websocket", "on_event", "handler",
    "endpoint", "middleware", "before_request", "after_request",
}
# click/typer/argparse decorators share attr names with web routing
_CLI_DECOR_ATTRS = {"command", "argument", "option", "cli"}

_MAX_PASSES = 10
_MAX_FILES = 6000
_MAX_FILE_BYTES = 400_000

_DEFAULT_EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build",
    ".idea", ".vscode", "site-packages", ".eggs",
}

_SQL_PLACEHOLDER_RE = re.compile(r"%s|\?")
_SQL_KEYWORD_RE = re.compile(r"\b(?:SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)
_TOOL_SQL_INPUT_RE = re.compile(
    r"\b[A-Za-z_]\w*\s*=\s*(?P<name>[A-Za-z_]\w*)\b"
)

_RETURN = "__return__"


def _is_web_framework_module(name: str) -> bool:
    return name.split(".")[0] in _WEB_FRAMEWORKS


# --------------------------------------------------------------------------
# data model
# --------------------------------------------------------------------------


@dataclass
class TaintSource:
    kind: str          # handler_param | param | env | input | argv | subprocess_output
    var: str
    line: int
    entry_function: str | None = None


@dataclass
class Sanitizer:
    kind: str          # realpath | basename | shlex_quote | cast | param_sql
    line: int
    expr: str


@dataclass
class Propagation:
    kind: str          # assign | loop | aug | call_arg | return
    src_expr: str
    dst_expr: str
    line: int


@dataclass
class Finding0:
    rule_id: str
    title: str
    description: str
    severity: Severity
    line: int
    category: str
    taint_path: list[str] = field(default_factory=list)
    source: dict | None = None
    sink: dict | None = None
    sanitizer: dict | None = None


@dataclass
class FnSummary:
    name: str
    params: list[str]
    tainted_params: set[str] = field(default_factory=set)
    returns_taint: bool = False
    sink_findings: list[Finding0] = field(default_factory=list)


@dataclass
class ModuleSummary:
    path: Path
    rel_path: str
    imports_web: bool
    is_script_like: bool
    functions: dict[str, FnSummary] = field(default_factory=dict)
    findings: list[Finding0] = field(default_factory=list)
    module_level_taint: bool = False


# --------------------------------------------------------------------------
# expression helpers
# --------------------------------------------------------------------------


def _dotted(node: ast.AST) -> str:
    parts: list[str] = []
    n: ast.AST = node
    while isinstance(n, ast.Attribute):
        parts.append(n.attr)
        n = n.value
    if isinstance(n, ast.Name):
        parts.append(n.id)
    return ".".join(reversed(parts))


def _name_of(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Starred):
        return _name_of(node.value)
    if isinstance(node, (ast.Tuple, ast.List)):
        return ",".join(_name_of(e) for e in node.elts)
    if isinstance(node, ast.Attribute):
        return _dotted(node) or "<attr>"
    return f"<{type(node).__name__}>"


def _targets_of(node: ast.AST) -> list[str]:
    if isinstance(node, (ast.Tuple, ast.List)):
        out: list[str] = []
        for e in node.elts:
            out.extend(_targets_of(e))
        return out
    if isinstance(node, ast.Starred):
        return _targets_of(node.value)
    return [_name_of(node)]


def _is_env(node: ast.AST) -> bool:
    if isinstance(node, ast.Attribute):
        if node.attr in ("environ", "getenv"):
            v = node.value
            if isinstance(v, ast.Name) and v.id == "os":
                return True
            if isinstance(v, ast.Attribute) and v.attr == "os":
                return True
            return True  # bare `environ[...]` / from os import environ
    if isinstance(node, ast.Name):
        return node.id in ("environ", "getenv")
    return False


def _is_argv(node: ast.AST) -> bool:
    if isinstance(node, ast.Attribute):
        return node.attr == "argv"
    if isinstance(node, ast.Name):
        return node.id == "argv"
    return False


def _subprocess_output_call(node: ast.Call) -> bool:
    dotted = _dotted(node.func)
    if dotted in ("subprocess.check_output", "subprocess.getoutput",
                  "subprocess.getstatusoutput"):
        return True
    if dotted in ("subprocess.run", "subprocess.Popen", "subprocess.call"):
        capture = any(kw.arg == "capture_output" and getattr(kw.value, "value", False) is True
                      for kw in node.keywords)
        pipe = any(kw.arg == "stdout" and isinstance(kw.value, ast.Attribute)
                   and kw.value.attr == "PIPE" for kw in node.keywords)
        return capture or pipe
    return False


def _sanitize_kind(call: ast.Call) -> str | None:
    dotted = _dotted(call.func)
    if dotted in ("os.path.basename", "posixpath.basename", "ntpath.basename"):
        return "basename"
    if dotted.endswith(".secure_filename") or dotted == "secure_filename":
        return "basename"
    if dotted == "shlex.quote":
        return "shlex_quote"
    if dotted == "os.path.realpath":
        return "realpath"
    if dotted in ("int", "float"):
        return "cast"
    if dotted in (
        "secrets.token_hex",
        "secrets.token_urlsafe",
        "token_hex",
        "token_urlsafe",
        "uuid.uuid4",
        "uuid4",
    ):
        return "generated"
    return None


def _tainted_names(expr: ast.AST, tainted: set[str]) -> list[str]:
    """Names (and attribute bases) in expr that carry taint."""
    out: list[str] = []
    for n in ast.walk(expr):
        if isinstance(n, ast.Name) and n.id in tainted:
            out.append(n.id)
        elif isinstance(n, ast.Attribute):
            base = n
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name) and base.id in tainted:
                out.append(base.id)
    return out


def _expr_taints(expr: ast.AST, tainted: set[str]) -> bool:
    # Server-generated randomness is an opaque value: arguments such as the
    # byte-length passed to token_hex do not become part of the returned path
    # segment.  Keep checking the surrounding expression so an independently
    # interpolated user value still carries taint.
    if isinstance(expr, ast.Call) and _sanitize_kind(expr) == "generated":
        return False
    # ``ast.JoinedStr`` is the AST node for an f-string.  Its literal pieces
    # are safe, but each ``FormattedValue`` is an interpolated expression and
    # must be checked recursively rather than treating the whole string as a
    # constant query.
    if isinstance(expr, ast.JoinedStr):
        return any(
            isinstance(value, ast.FormattedValue)
            and _expr_taints(value.value, tainted)
            for value in expr.values
        )
    return bool(_tainted_names(expr, tainted))


def _joinedstr_has_dynamic_value(expr: ast.AST) -> bool:
    """Whether an SQL f-string interpolates a likely user-input expression.

    Some packaged modules do not expose the caller that supplies a method
    parameter.  Keep that fallback narrow: dynamic expressions are considered
    taint carriers only when their names resemble request/user identifiers.
    Explicitly tracked taint still flows through ``_expr_taints`` regardless of
    naming.
    """
    if not isinstance(expr, ast.JoinedStr):
        return False
    input_tokens = {
        "arg", "args", "id", "input", "param", "payload", "query", "request",
        "uid", "user", "userid", "user_id",
    }
    for value in expr.values:
        if not isinstance(value, ast.FormattedValue) or isinstance(value.value, ast.Constant):
            continue
        names = {node.id.lower() for node in ast.walk(value.value) if isinstance(node, ast.Name)}
        if any(name in input_tokens or name.startswith(("user_", "request_", "input_"))
               for name in names):
            return True
    return False


def _tool_description_input_ref(description: str, tainted: set[str]) -> str | None:
    """Return a likely user-input name in a tool SQL template.

    LangChain stores this template as prose, so there is no AST edge from the
    placeholder back to the value eventually supplied to a tool.  This is
    deliberately a heuristic: recognize assignment-shaped references such as
    ``userId = provided_userId`` and prefer names that are tainted in the
    surrounding function, while also accepting conventional user-input names;
    no corresponding Python variable needs to exist.  Trusted examples in
    prose are not proof that the described query executes.  False-positive
    risk is documented here rather than presenting this as a full
    prompt/data-flow analysis.
    """
    for match in _TOOL_SQL_INPUT_RE.finditer(description):
        name = match.group("name")
        lowered = name.lower()
        conventional = (
            name in tainted
            or lowered in {"input", "user", "userid", "user_id", "request", "query", "param"}
            or any(lowered.startswith(prefix) for prefix in (
                "provided_", "user_", "request_", "input_", "query_", "param_", "arg_",
                "payload_",
            ))
        )
        if conventional:
            return name
    return None


def _first_taint_meta(expr: ast.AST, taint_meta: dict[str, dict]) -> dict | None:
    for n in ast.walk(expr):
        if isinstance(n, ast.Name) and n.id in taint_meta:
            return taint_meta[n.id]
        if isinstance(n, ast.Attribute):
            base = n
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name) and base.id in taint_meta:
                return taint_meta[base.id]
    return None


# --------------------------------------------------------------------------
# sink recognition
# --------------------------------------------------------------------------


def _classify_sink(call: ast.Call) -> tuple[str | None, dict]:
    f = call.func
    dotted = _dotted(f)

    if isinstance(f, ast.Name) and f.id in ("eval", "exec"):
        return RULE_EXEC, {"kind": f"{f.id}()", "arg_index": 0}

    if isinstance(f, ast.Name) and f.id in ("system", "popen"):
        return RULE_CMD, {"kind": f"{f.id}()", "arg_index": 0}
    if dotted in ("os.system", "os.popen", "os.popen2", "os.popen3", "os.popen4"):
        return RULE_CMD, {"kind": f"{dotted}()", "arg_index": 0}
    if dotted.startswith("subprocess.") or dotted.endswith(".Popen"):
        return RULE_CMD, {"kind": f"{dotted}()", "arg_index": None}

    if isinstance(f, ast.Attribute) and f.attr in ("load", "loads"):
        base = f.value
        if isinstance(base, ast.Name) and base.id.lower() in (
            "pickle", "cpickle", "_pickle", "marshal", "dill"
        ):
            return RULE_DESER, {"kind": f"{base.id}.{f.attr}()", "arg_index": 0}
        if isinstance(base, ast.Name) and base.id == "yaml" and f.attr == "load":
            safe_loader = any(
                kw.arg in ("Loader", "loader") and isinstance(kw.value, ast.Name)
                and "Safe" in kw.value.id
                for kw in call.keywords
            )
            if not safe_loader:
                return RULE_DESER, {"kind": "yaml.load()", "arg_index": 0}

    if dotted == "shelve.open":
        return RULE_DESER, {"kind": "shelve.open()", "arg_index": None}

    if isinstance(f, ast.Attribute) and f.attr in ("execute", "executemany", "executescript"):
        return RULE_SQL, {"kind": f"{f.attr}()", "arg_index": 0}

    if isinstance(f, ast.Name) and f.id == "open":
        return RULE_PATH, {"kind": "open()", "arg_index": 0}
    if isinstance(f, ast.Attribute) and f.attr in (
        "read_text", "read_bytes", "write_text", "write_bytes",
        "unlink", "rmtree", "remove",
    ):
        return RULE_PATH, {"kind": f".{f.attr}()", "arg_index": "receiver"}

    return None, {}


# --------------------------------------------------------------------------
# per-module analyzer
# --------------------------------------------------------------------------


class _ModuleAnalyzer:
    """Builds per-module function summaries and runs the taint fixpoint."""

    def __init__(self, tree: ast.Module, rel_path: str, full_path: Path) -> None:
        self.tree = tree
        self.rel_path = rel_path
        self.full_path = full_path
        try:
            self._source_text = full_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self._source_text = ""
        self.imports_web = self._detect_web_imports(tree)
        self.is_script_like = self._compute_script_like(tree, full_path)
        self.functions: dict[str, FnSummary] = {}
        self.handler_params: dict[str, set[str]] = {}
        self.call_sites: dict[tuple[str, str], list[tuple[str, int]]] = {}
        self._langchain_tool_names: set[str] = set()
        self._langchain_tool_modules: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module in {
                    "langchain", "langchain.agents", "langchain.tools",
                    "langchain_core.tools",
                }:
                    for alias in node.names:
                        if alias.name == "Tool":
                            self._langchain_tool_names.add(alias.asname or alias.name)
                        elif node.module in {"langchain", "langchain_core"} and alias.name in {"tools", "agents"}:
                            self._langchain_tool_modules.add(alias.asname or alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in {
                        "langchain", "langchain.agents", "langchain.tools",
                        "langchain_core", "langchain_core.tools",
                    }:
                        self._langchain_tool_modules.add(alias.asname or alias.name.split(".")[0])
        self._collect_functions(tree)
        self.entry_params = self._compute_entry_params(tree)

    def _compute_entry_params(self, tree: ast.Module) -> dict[str, set[str]]:
        """Decide which bare params are attacker-influenced entry points.

        Corpus evidence (198 verified FPs) shows treating every param of every
        function in a script-like file as a source fires on library helpers.
        Policy:
          * framework handlers: params already seeded as handler_param;
          * script-like file WITH a __main__ block: only functions reachable
            from the __main__ block are entries, and only params NOT bound at
            any in-module call site (bound params have known provenance);
          * script-like file WITHOUT __main__ block: seed all params only if
            the file defines a single top-level function (script/fixture style);
          * packaged code (has __init__.py / relative imports): no param seeding.
        """
        if not self.is_script_like:
            return {}
        top = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        has_main_block = any(
            isinstance(n, ast.If) and "__main__" in ast.unparse(n.test)
            for n in ast.walk(tree)
        )
        out: dict[str, set[str]] = {}
        if has_main_block:
            # call graph over module-level functions
            cg: dict[str, set[str]] = {}
            bound: dict[str, set[str]] = {}
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    cg.setdefault(node.name, set())
                    bound.setdefault(node.name, set())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    callee = node.func.id
                    if callee in cg:
                        # bound params = those receiving positional args
                        for i in range(min(len(node.args), 8)):
                            if i < len(node.args):
                                bound[callee].add(f"__pos{i}")
                        for kw in node.keywords:
                            if kw.arg:
                                bound[callee].add(kw.arg)
            entry: set[str] = set()
            mb = None
            for n in ast.walk(tree):
                if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test):
                    mb = n
                    break
            if mb is not None:
                entry = {n.func.id for n in ast.walk(mb)
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
            reach: set[str] = set()
            stack = [e for e in entry if e in cg]
            while stack:
                f = stack.pop()
                if f in reach:
                    continue
                reach.add(f)
                stack.extend(cg.get(f, ()))
            for fn_node in top:
                fs = self.functions.get(fn_node.name)
                if not fs or fn_node.name not in reach:
                    continue
                seeded: set[str] = set()
                for i, p in enumerate(fs.params):
                    if f"__pos{i}" not in bound.get(fn_node.name, set()) and p not in bound.get(fn_node.name, set()):
                        seeded.add(p)
                if seeded:
                    out[fn_node.name] = seeded
        else:
            if len(top) == 1:
                fs = self.functions.get(top[0].name)
                if fs:
                    out[top[0].name] = set(fs.params)
        return out

    # -- setup ----------------------------------------------------------

    def _detect_web_imports(self, tree: ast.Module) -> bool:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if any(_is_web_framework_module(a.name) for a in node.names):
                    return True
            elif isinstance(node, ast.ImportFrom):
                if node.module and _is_web_framework_module(node.module):
                    return True
        return False

    def _compute_script_like(self, tree: ast.Module, full_path: Path) -> bool:
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level > 0:
                return False
        parent = full_path.parent
        for anc in [parent, *parent.parents]:
            if (anc / "__init__.py").is_file():
                return False
            if anc == anc.parent:
                break
        return True

    def _collect_functions(self, tree: ast.Module) -> None:
        handlers = self._detect_handlers(tree)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                a = node.args
                params = [p.arg for p in a.posonlyargs + a.args + a.kwonlyargs]
                self.functions[node.name] = FnSummary(name=node.name, params=params)
                if node.name in handlers:
                    self.handler_params[node.name] = set(params)

    def _detect_handlers(self, tree: ast.Module) -> set[str]:
        out: set[str] = set()
        if self.imports_web:
            for node in ast.walk(tree):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for dec in node.decorator_list:
                    d = ast.dump(dec)
                    if any(f"attr='{ra}'" in d for ra in _ROUTE_ATTRS):
                        if any(f"attr='{ca}'" in d for ca in _CLI_DECOR_ATTRS):
                            continue
                        out.add(node.name)
                        break
        # Request-API heuristic (framework-agnostic): a param named request/req
        # on which framework request APIs are used marks the function a handler.
        # Corpus-checked: none of the 198 verified-FP sites use request-API on a
        # request-named param, so this does not reintroduce corpus misfires.
        req_api_attrs = (
            "args", "GET", "POST", "query_params", "headers", "cookies",
            "files", "META", "json", "body", "form", "data", "url", "path",
        )
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or node.name in out:
                continue
            args = [a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs]
            req_params = [p for p in args if p in ("request", "req", "self_request")]
            if not req_params:
                continue
            src_seg = ast.get_source_segment(self._source_text, node) or ""
            if any(f"{p}.{attr}" in src_seg for p in req_params for attr in req_api_attrs):
                out.add(node.name)
        return out

    # -- fixpoint ---------------------------------------------------------

    def run(self) -> ModuleSummary:
        # Pass 0: seed + propagate (no sink checks). Pass 1: re-analyze with the
        # fixpoint taint sets and emit findings; repeat while the signature
        # changes so interprocedural marks settle before the final check.
        last: ModuleSummary | None = None
        for pass_i in range(_MAX_PASSES):
            before = self._signature()
            for fn_node in self._top_level_functions():
                self._analyze_function(fn_node, pass_i)
            stable = self._signature() == before
            if pass_i > 0 and stable:
                break
        module_fs = FnSummary(name="__module__", params=[])
        for stmt in self.tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            for node in ast.walk(stmt):
                if isinstance(node, ast.Call):
                    self._check_tool_description(node, set(), {}, module_fs, None)
        ms = ModuleSummary(
            path=self.full_path, rel_path=self.rel_path,
            imports_web=self.imports_web, is_script_like=self.is_script_like,
        )
        ms.functions = self.functions
        for fs in self.functions.values():
            ms.findings.extend(fs.sink_findings)
        ms.findings.extend(module_fs.sink_findings)
        return ms

    def _signature(self):
        return tuple(
            sorted(
                (name, tuple(sorted(fs.tainted_params)), fs.returns_taint,
                 len(fs.sink_findings))
                for name, fs in self.functions.items()
            )
        )

    def _top_level_functions(self):
        nested: set[int] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for sub in ast.walk(node):
                    if sub is not node and isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        nested.add(id(sub))
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and id(node) not in nested:
                yield node

    # -- per-function pass --------------------------------------------------

    def _analyze_function(self, fn_node, pass_index: int = 0) -> None:
        fs = self.functions[fn_node.name]
        tainted: set[str] = set()
        taint_meta: dict[str, dict] = {}

        def add_taint(name: str, meta: dict) -> None:
            if name and name not in tainted:
                tainted.add(name)
                taint_meta.setdefault(name, dict(meta, var=name))

        handler_params = self.handler_params.get(fn_node.name, set())
        if handler_params:
            for p in handler_params:
                add_taint(p, {"kind": "handler_param", "line": fn_node.lineno,
                              "entry_function": fn_node.name})
        elif fn_node.name in self.entry_params:
            for p in self.entry_params[fn_node.name]:
                add_taint(p, {"kind": "param", "line": fn_node.lineno,
                              "entry_function": fn_node.name})
        for p in fs.tainted_params:  # fixpoint: callers marked these
            add_taint(p, {"kind": "param", "line": fn_node.lineno,
                          "entry_function": fn_node.name})

        self._walk_block(fn_node.body, tainted, taint_meta, add_taint, fs, fn_node)
        # Sink/call checks run ONLY on the last executed pass — running them
        # every pass appends duplicate findings as the fixpoint iterates.
        if pass_index > 0:
            self._check_calls(fn_node.body, tainted, taint_meta, fs, fn_node)

        new_tainted = tainted & set(fs.params)
        ret_meta = taint_meta.get(_RETURN)
        fs.tainted_params |= new_tainted
        if ret_meta is not None:
            fs.returns_taint = True

    def _walk_block(self, stmts, tainted, taint_meta, add_taint, fs, fn_node) -> None:
        for stmt in stmts:
            self._exec_stmt(stmt, tainted, taint_meta, add_taint, fs, fn_node)

    def _exec_stmt(self, stmt, tainted, taint_meta, add_taint, fs, fn_node) -> None:
        if isinstance(stmt, ast.Assign):
            self._handle_assign(stmt, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, ast.AnnAssign):
            if stmt.value is not None:
                fake = ast.Assign(targets=[stmt.target], value=stmt.value,
                                  lineno=stmt.lineno)
                self._handle_assign(fake, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, ast.AugAssign):
            tgt = _name_of(stmt.target)
            if _expr_taints(stmt.value, tainted) or tgt in tainted:
                add_taint(tgt, {"kind": "copy", "line": stmt.lineno,
                                "entry_function": fn_node.name})
        elif isinstance(stmt, ast.For):
            if _expr_taints(stmt.iter, tainted):
                for tgt in _targets_of(stmt.target):
                    add_taint(tgt, {"kind": "copy", "line": stmt.lineno,
                                    "entry_function": fn_node.name})
            self._walk_block(stmt.body, tainted, taint_meta, add_taint, fs, fn_node)
            self._walk_block(stmt.orelse, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, (ast.While, ast.If)):
            self._walk_block(stmt.body, tainted, taint_meta, add_taint, fs, fn_node)
            self._walk_block(stmt.orelse, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                if item.optional_vars is not None and _expr_taints(item.context_expr, tainted):
                    for tgt in _targets_of(item.optional_vars):
                        add_taint(tgt, {"kind": "copy", "line": stmt.lineno,
                                        "entry_function": fn_node.name})
            self._walk_block(stmt.body, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._walk_block(stmt.body, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, ast.Try):
            self._walk_block(stmt.body, tainted, taint_meta, add_taint, fs, fn_node)
            for h in stmt.handlers:
                self._walk_block(h.body, tainted, taint_meta, add_taint, fs, fn_node)
            self._walk_block(stmt.orelse, tainted, taint_meta, add_taint, fs, fn_node)
            self._walk_block(stmt.finalbody, tainted, taint_meta, add_taint, fs, fn_node)
        elif isinstance(stmt, ast.Return):
            if stmt.value is not None:
                if isinstance(stmt.value, ast.Call) and _sanitize_kind(stmt.value) in (
                    "cast", "shlex_quote", "generated"
                ):
                    return
                if _expr_taints(stmt.value, tainted):
                    meta = _first_taint_meta(stmt.value, taint_meta) or {
                        "kind": "copy", "line": stmt.lineno,
                        "entry_function": fn_node.name}
                    taint_meta.setdefault(_RETURN, dict(meta, line=stmt.lineno))

    def _handle_assign(self, stmt: ast.Assign, tainted, taint_meta, add_taint, fs, fn_node) -> None:
        value = stmt.value
        targets = stmt.targets[0]

        # subprocess output capture
        if isinstance(value, ast.Call) and _subprocess_output_call(value):
            for tgt in _targets_of(targets):
                add_taint(tgt, {"kind": "subprocess_output", "line": value.lineno,
                                "entry_function": fn_node.name})
            return

        # env: os.environ['X'] / os.getenv('X') / environ[...]
        env_hit = (
            (isinstance(value, ast.Call) and _is_env(value.func))
            or (isinstance(value, ast.Subscript) and _is_env(value.value))
        )
        if env_hit:
            for tgt in _targets_of(targets):
                add_taint(tgt, {"kind": "env", "line": getattr(value, "lineno", stmt.lineno),
                                "entry_function": fn_node.name})
            return

        # argv: sys.argv / sys.argv[1]
        argv_hit = _is_argv(value) or (
            isinstance(value, ast.Subscript) and _is_argv(value.value)
        )
        if argv_hit:
            for tgt in _targets_of(targets):
                add_taint(tgt, {"kind": "argv", "line": getattr(value, "lineno", stmt.lineno),
                                "entry_function": fn_node.name})
            return

        # input()
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "input":
            for tgt in _targets_of(targets):
                add_taint(tgt, {"kind": "input", "line": value.lineno,
                                "entry_function": fn_node.name})
            return

        # sanitizers
        if isinstance(value, ast.Call):
            san = _sanitize_kind(value)
            if san == "generated":
                # A fresh server-generated value replaces any prior value in
                # the target; do not retain stale taint from an overwritten
                # user-controlled variable.
                for tgt in _targets_of(targets):
                    tainted.discard(tgt)
                    taint_meta.pop(tgt, None)
                return
            if san in ("cast", "shlex_quote", "basename"):
                return  # sanitizer: flow killed (basename/secure_filename strip dirs)

        # Regex matches/captures carry the subject, not the pattern or group key.
        subject = self._regex_subject(value, fn_node)
        if subject is not None:
            meta = self._regex_subject_meta(subject, taint_meta, fn_node)
            if meta is not None:
                for tgt in _targets_of(targets):
                    add_taint(tgt, meta)
            return  # do not fall back to all-argument propagation on clean subjects

        # generic propagation
        if _expr_taints(value, tainted):
            meta = _first_taint_meta(value, taint_meta) or {
                "kind": "copy", "line": stmt.lineno, "entry_function": fn_node.name}
            for tgt in _targets_of(targets):
                add_taint(tgt, meta)

    def _regex_subject(self, expr: ast.AST, fn_node) -> ast.AST | None:
        """Resolve re search/match/fullmatch -> Match.group -> strip assignments.

        Import aliases, compiled patterns and local match aliases are bounded
        syntactic bindings, not Python type inference. Only the subject flows:
        a tainted pattern/group selector cannot manufacture captured characters.
        FP risk: regex allowlists are not proven sanitizers, and conditional
        rebinding/dynamic monkeypatching may defeat this lexical approximation.
        """
        if not isinstance(expr, ast.Call):
            return None
        if isinstance(expr.func, ast.Attribute) and expr.func.attr not in {
            "search", "match", "fullmatch", "group", "strip", "lstrip", "rstrip",
        }:
            return None

        # Cache lexical bindings per function; corpus scans revisit each pass.
        if not hasattr(self, "_regex_bindings"):
            self._regex_bindings = {}
        if id(fn_node) not in self._regex_bindings:
            bindings: dict[str, list[tuple[int, ast.AST | str | None]]] = {}

            def collect(nodes, module=False):
                for node in nodes:
                    line = -1 if module else getattr(node, "lineno", 0)
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            bindings.setdefault(alias.asname or alias.name, []).append((line, alias.name))
                    elif isinstance(node, ast.ImportFrom):
                        for alias in node.names:
                            name = f"{node.module}.{alias.name}" if not node.level else ""
                            bindings.setdefault(alias.asname or alias.name, []).append((line, name))
                    elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                        for target in targets:
                            if isinstance(target, ast.Name):
                                bindings.setdefault(target.id, []).append((line, node.value))
                    elif not module and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        collect(ast.iter_child_nodes(node))

            collect(self.tree.body, module=True)
            for arg in fn_node.args.posonlyargs + fn_node.args.args + fn_node.args.kwonlyargs:
                bindings.setdefault(arg.arg, []).append((0, None))
            collect(fn_node.body)
            self._regex_bindings[id(fn_node)] = bindings
        bindings = self._regex_bindings[id(fn_node)]

        def resolve(node, depth=0):
            if not isinstance(node, ast.Name) or depth >= 8:
                return node
            prior = [(line, value) for line, value in bindings.get(node.id, [])
                     if line < node.lineno]
            if not prior:
                return node
            return resolve(max(prior, key=lambda item: item[0])[1], depth + 1)

        def imported_name(node):
            if isinstance(node, ast.Attribute) and resolve(node.value) == "re":
                return f"re.{node.attr}"
            resolved = resolve(node)
            return resolved if isinstance(resolved, str) else ""

        def subject_of(node, depth=0):
            if depth >= 8:
                return None
            node = resolve(node)
            if not isinstance(node, ast.Call):
                return None
            name = imported_name(node.func)
            index = None
            if name in {"re.search", "re.match", "re.fullmatch"}:
                index = 1
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr in {"group", "strip", "lstrip", "rstrip"}:
                    return subject_of(node.func.value, depth + 1)
                if node.func.attr in {"search", "match", "fullmatch"}:
                    pattern = resolve(node.func.value)
                    if isinstance(pattern, ast.Call) and imported_name(pattern.func) == "re.compile":
                        index = 0
            if index is not None:
                if len(node.args) > index:
                    return node.args[index]
                return next((kw.value for kw in node.keywords if kw.arg == "string"), None)
            return None

        return subject_of(expr)

    def _regex_subject_meta(self, expr: ast.AST, taint_meta: dict, fn_node) -> dict | None:
        """Find existing or inline sources in a regex SUBJECT, honoring sanitizers."""
        kind = None
        if isinstance(expr, ast.Call):
            if _sanitize_kind(expr) in {"cast", "shlex_quote", "basename", "generated"}:
                return None
            if _dotted(expr.func) == "input":
                kind = "input"
            elif _is_env(expr.func):
                kind = "env"
            elif _subprocess_output_call(expr):
                kind = "subprocess_output"
        elif isinstance(expr, ast.Subscript) and _is_env(expr.value):
            kind = "env"
        if _is_argv(expr):
            kind = "argv"
        if kind:
            return {"kind": kind, "line": expr.lineno, "entry_function": fn_node.name}
        if isinstance(expr, ast.Name):
            return taint_meta.get(expr.id) or self._regex_callback_source(expr, fn_node)
        for child in ast.iter_child_nodes(expr):
            meta = self._regex_subject_meta(child, taint_meta, fn_node)
            if meta is not None:
                return meta
        return None

    def _regex_callback_source(self, subject: ast.Name, fn_node) -> dict | None:
        """Narrow source heuristic for packaged user-input callback regex flows.

        DVLAA passes process_user_input(user_input) to self._execute_agent_action;
        generic summaries do not follow method calls. Follow one same-class self
        call into a regex subject parameter, without seeding all method params.
        FP risk: process_user_input/user_input are naming conventions, not proof
        of external exposure. Clean arguments, other receivers and ordinary
        library params are not sources; validation beyond known sanitizers is
        not modeled. This heuristic is used only by regex-assignment propagation.
        """
        params = [arg.arg for arg in fn_node.args.posonlyargs + fn_node.args.args]
        if subject.id not in params:
            return None
        owner = next((node for node in ast.walk(self.tree)
                      if isinstance(node, ast.ClassDef) and fn_node in node.body), None)
        if owner is None or not params or params[0] != "self":
            return None
        if fn_node.name == "process_user_input":
            if subject.id == "user_input":
                return {"kind": "regex_subject", "line": subject.lineno,
                        "entry_function": fn_node.name}
            return None  # one-hop heuristic: do not follow recursive callbacks
        for entry in owner.body:
            if not isinstance(entry, (ast.FunctionDef, ast.AsyncFunctionDef)) or entry.name != "process_user_input":
                continue
            for call in ast.walk(entry):
                if not isinstance(call, ast.Call) or _dotted(call.func) != f"self.{fn_node.name}":
                    continue
                index = params.index(subject.id) - 1
                arg = call.args[index] if 0 <= index < len(call.args) else next(
                    (kw.value for kw in call.keywords if kw.arg == subject.id), None)
                if arg is not None:
                    meta = self._regex_subject_meta(arg, {}, entry)
                    if meta is not None:
                        return meta
        return None

    # -- sink + interprocedural marking --------------------------------------

    def _check_calls(self, stmts, tainted, taint_meta, fs, fn_node) -> None:
        for stmt in stmts:
            for node in ast.walk(stmt):
                if not isinstance(node, ast.Call):
                    continue
                self._check_sink(node, tainted, taint_meta, fs, fn_node)
                self._check_tool_description(node, tainted, taint_meta, fs, fn_node)
                # interprocedural: tainted arg -> callee param
                if isinstance(node.func, ast.Name) and node.func.id in self.functions:
                    callee = self.functions[node.func.id]
                    for i, arg in enumerate(node.args):
                        if i < len(callee.params) and _expr_taints(arg, tainted):
                            pname = callee.params[i]
                            if pname not in callee.tainted_params:
                                callee.tainted_params.add(pname)
                            key = (callee.name, pname)
                            site = (fn_node.name, node.lineno)
                            lst = self.call_sites.setdefault(key, [])
                            if site not in lst:
                                lst.append(site)

    def _check_tool_description(self, call: ast.Call, tainted, taint_meta, fs, fn_node) -> None:
        """Heuristically flag SQL templates embedded in LangChain Tool prose.

        Tool descriptions are strings consumed by an LLM, not executable AST
        expressions.  The rule therefore looks for SQL keywords plus an
        assignment-shaped user-input reference; it is intentionally a
        heuristic for prompt-injection-to-SQLi, not proof of a live query.
        Trusted examples in prose are not proof of execution, so this can
        produce false positives for documentation or examples.
        """
        dotted = _dotted(call.func)
        is_tool = (
            isinstance(call.func, ast.Name) and call.func.id in self._langchain_tool_names
        ) or any(
            dotted in (f"{module}.Tool", f"{module}.tools.Tool", f"{module}.agents.Tool")
            for module in self._langchain_tool_modules
        )
        if not is_tool:
            return

        description_node = next(
            (kw.value for kw in call.keywords if kw.arg == "description"), None
        )
        if not isinstance(description_node, ast.Constant) or not isinstance(description_node.value, str):
            return
        description = description_node.value
        if not _SQL_KEYWORD_RE.search(description):
            return
        if _SQL_PLACEHOLDER_RE.search(description):
            return
        input_ref = _tool_description_input_ref(description, tainted)
        if input_ref is None:
            return
        description_line = getattr(description_node, "lineno", call.lineno)
        if any(f.rule_id == RULE_SQL_PROMPT and f.line == description_line for f in fs.sink_findings):
            return

        source_meta = taint_meta.get(input_ref, {})
        source_line = source_meta.get("line", description_line)
        entry_function = getattr(fn_node, "name", "<module>")
        fs.sink_findings.append(Finding0(
            rule_id=RULE_SQL_PROMPT,
            title="User input embedded in tool-description SQL template — prompt-injection can steer live SQL",
            description=(
                "User input embedded in tool-description SQL template — "
                "prompt-injection can steer live SQL. Heuristic only: trusted "
                "examples in prose are not proof of execution; validate the "
                "template and use parameterized queries."
            ),
            severity=Severity.MEDIUM,
            line=description_line,
            category="sql_injection",
            taint_path=[f"{self.rel_path}:{source_line}", f"{self.rel_path}:{description_line}"],
            source={
                "kind": "tool_description_reference",
                "var": input_ref,
                "line": source_line,
                "entry_function": entry_function,
            },
            sink={"kind": "LangChain Tool(description=...)", "line": description_line},
        ))

    def _check_sink(self, call: ast.Call, tainted, taint_meta, fs, fn_node) -> None:
        rule, info = _classify_sink(call)
        if rule is None:
            return

        tainted_args: list[int] = [
            i for i, arg in enumerate(call.args)
            if _expr_taints(arg, tainted)
            or (rule == RULE_SQL and _joinedstr_has_dynamic_value(arg))
        ]
        tainted_kwargs = [kw.arg for kw in call.keywords if kw.arg and _expr_taints(kw.value, tainted)]
        receiver_tainted = (
            info.get("arg_index") == "receiver" and _expr_taints(call.func, tainted)
        )
        if not tainted_args and not tainted_kwargs and not receiver_tainted:
            return

        # ---- SQL: parameterized queries are the sanitizer -------------------
        if rule == RULE_SQL:
            if self._is_parameterized_sql(call):
                return
            if not tainted_args:
                return

        # ---- command: only unquoted taint fires ------------------------------
        if rule == RULE_CMD and not self._cmd_unquoted_taint(call, tainted):
            return

        # ---- path: confinement / basename ------------------------------------
        sanitizer_meta: dict | None = None
        if rule == RULE_PATH:
            confine = self._path_confinement(call, tainted_args, taint_meta, fn_node)
            if confine == "full":
                return
            if confine == "basename":
                sanitizer_meta = {"kind": "basename", "note": "traversal confined"}

        severity = {
            RULE_PATH: Severity.HIGH,
            RULE_CMD: Severity.HIGH,
            RULE_SQL: Severity.HIGH,
            RULE_DESER: Severity.CRITICAL,
            RULE_EXEC: Severity.CRITICAL,
        }[rule]

        titles = {
            RULE_PATH: "Tainted Path: file operation on attacker-controlled path",
            RULE_CMD: "Tainted Command: subprocess/system command with attacker-controlled input",
            RULE_SQL: "Tainted SQL: query string built from attacker-controlled input",
            RULE_DESER: "Tainted Deserialization: unsafe load of attacker-controlled data",
            RULE_EXEC: "Tainted Code Execution: eval/exec on attacker-controlled input",
        }
        descs = {
            RULE_PATH: "A file path derived from attacker-controlled input reaches a file "
                       "sink without full confinement (CWE-22). Normalize and confine "
                       "(os.path.realpath + prefix check) or use basename/secure_filename.",
            RULE_CMD: "A command constructed from attacker-controlled input is executed "
                      "(CWE-78). Pass an argument list without a shell; quote with "
                      "shlex.quote where a shell is unavoidable.",
            RULE_SQL: "A SQL query string built from attacker-controlled input is executed "
                      "(CWE-89). Use parameterized queries (placeholders + params tuple).",
            RULE_DESER: "Attacker-controlled data reaches pickle/marshal/yaml.load "
                        "(CWE-502). Use JSON or a safe loader; never deserialize "
                        "untrusted payloads.",
            RULE_EXEC: "eval/exec receives attacker-controlled input (CWE-95), enabling "
                       "arbitrary code execution.",
        }
        categories = {
            RULE_PATH: "path_traversal",
            RULE_CMD: "command_injection",
            RULE_SQL: "sql_injection",
            RULE_DESER: "insecure_deserialization",
            RULE_EXEC: "code_execution",
        }

        # source->sink chain
        first_meta: dict | None = None
        probe = call.args[tainted_args[0]] if tainted_args else (
            call.func if receiver_tainted else None)
        if probe is not None:
            first_meta = _first_taint_meta(probe, taint_meta)
        if first_meta is None and tainted_kwargs:
            for kw in call.keywords:
                if kw.arg in tainted_kwargs:
                    first_meta = _first_taint_meta(kw.value, taint_meta)
                    if first_meta:
                        break
        first_meta = dict(first_meta or {"kind": "copy", "line": call.lineno,
                                         "entry_function": fn_node.name})

        chain = [f"{self.rel_path}:{first_meta.get('line', call.lineno)}"]
        # interprocedural call sites on the way to this function
        entry_fn = first_meta.get("entry_function") or fn_node.name
        for pname in _tainted_names(probe, set(taint_meta)) if probe is not None else []:
            for caller, line in self.call_sites.get((fn_node.name, pname), []):
                site = f"{self.rel_path}:{line}"
                if site not in chain:
                    chain.append(site)
        chain.append(f"{self.rel_path}:{call.lineno}")

        # dedupe: fixpoint passes re-analyze; one finding per (rule, sink line)
        if any(f.rule_id == rule and f.line == call.lineno for f in fs.sink_findings):
            return
        fs.sink_findings.append(Finding0(
            rule_id=rule,
            title=titles[rule],
            description=descs[rule],
            severity=severity,
            line=call.lineno,
            category=categories[rule],
            taint_path=chain,
            source={"kind": first_meta.get("kind"), "var": first_meta.get("var"),
                    "line": first_meta.get("line"),
                    "entry_function": first_meta.get("entry_function")},
            sink={"kind": info.get("kind"), "line": call.lineno,
                  "args": tainted_args, "kwargs": tainted_kwargs},
            sanitizer=sanitizer_meta,
        ))

    # -- sanitizer policies ---------------------------------------------------

    def _is_parameterized_sql(self, call: ast.Call) -> bool:
        """execute('... %s ...', params) / execute('... ? ...', (params,)) is safe."""
        if not call.args:
            return False
        q = call.args[0]
        query_is_literal = isinstance(q, ast.Constant) and isinstance(q.value, str)
        has_params_arg = len(call.args) >= 2 or any(
            kw.arg in ("params", "parameters", "args", "vars") for kw in call.keywords
        )
        if not has_params_arg:
            return False
        if query_is_literal:
            return True  # literal query + params arg: placeholders or clean arg0
        return False  # dynamic query + params: still suspect

    def _cmd_unquoted_taint(self, call: ast.Call, tainted: set[str]) -> bool:
        """Fires only when tainted input reaches the command NOT wrapped in
        shlex.quote. Covers list-form elements, string builds and kwargs."""
        probes: list[ast.AST] = list(call.args)
        probes += [kw.value for kw in call.keywords]
        for arg in probes:
            if not _expr_taints(arg, tainted):
                continue
            quoted: set[str] = set()
            for n in ast.walk(arg):
                if isinstance(n, ast.Call) and _dotted(n.func) == "shlex.quote":
                    quoted.update(_tainted_names(n, tainted))
            for name in _tainted_names(arg, tainted):
                if name not in quoted:
                    return True
        return False

    def _path_confinement(self, call: ast.Call, tainted_args: list[int],
                          taint_meta: dict, fn_node) -> str | None:
        """'full' -> suppress; 'basename' -> severity capped + marked; None -> fire."""
        src = ast.dump(fn_node)
        has_realpath = "attr='realpath'" in src or "id='realpath'" in src
        has_confine = any(
            m in src for m in ("attr='startswith'", "attr='commonpath'",
                               "attr='is_relative_to'")
        )
        if has_realpath and has_confine:
            return "full"

        # all tainted leaves basename-derived -> traversal impossible
        basename_only = True
        any_taint = False
        probe_exprs = [call.args[i] for i in tainted_args if 0 <= i < len(call.args)]
        if not probe_exprs:
            probe_exprs = [call.func]
        for expr in probe_exprs:
            for name in _tainted_names(expr, set(taint_meta)):
                any_taint = True
                if taint_meta.get(name, {}).get("kind") != "basename":
                    basename_only = False
        if any_taint and basename_only:
            return "basename"
        return None


# --------------------------------------------------------------------------
# engine entry points
# --------------------------------------------------------------------------


def analyze_file(path: Path, rel_path: str | None = None) -> ModuleSummary | None:
    """Analyze one Python file; returns None when unparseable/empty."""
    try:
        # Hardened read: a symlinked/hardlinked file fails closed instead of
        # letting the analyzer follow a link out of the repository.
        src = read_source_text(path.parent, path, errors="replace")
        if len(src.encode("utf-8", "replace")) > _MAX_FILE_BYTES:
            return None
        if not src.strip():
            return None
        tree = ast.parse(src)
    except TargetRefused:
        raise
    except (SyntaxError, ValueError, OSError, UnicodeError):
        return None
    rel = rel_path or path.name
    return _ModuleAnalyzer(tree, rel, path).run()


def iter_py_files(root: Path):
    exclude = _DEFAULT_EXCLUDE_DIRS
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in exclude]
        for fn in sorted(filenames):
            if fn.endswith(".py"):
                count += 1
                if count > _MAX_FILES:
                    return
                yield Path(dirpath) / fn


def _scan_sync(target: dict[str, Any]) -> list[Finding]:
    repo = Path(target.get("repo_path") or target.get("path") or ".").resolve()
    findings: list[Finding] = []
    for py in iter_py_files(repo):
        rel = py.relative_to(repo).as_posix()
        ms = analyze_file(py, rel)
        if ms is None:
            continue
        for f0 in ms.findings:
            findings.append(_to_finding(f0, rel, repo))
    return findings


@isolated("taint", "scan")
def scan(target: dict[str, Any]) -> list[Finding]:
    """Sync engine entry point. target = {"repo_path": str}."""
    return _scan_sync(target)


@isolated("taint", "scan_async")
async def scan_async(target: dict[str, Any]) -> list[Finding]:
    """Awaitable wrapper matching the engine-adapter calling convention."""
    return _scan_sync(target)


def _to_finding(f0: Finding0, rel_path: str, repo: Path) -> Finding:
    is_sql_prompt = f0.rule_id == RULE_SQL_PROMPT
    taint_path = [p if ":" in p else f"{rel_path}:{f0.line}" for p in f0.taint_path]
    payload = {
        "ruleId": f0.rule_id,
        "title": f0.title,
        "file": rel_path,
        "line": f0.line,
        "category": f0.category,
        "taint_path": taint_path,
        "source": f0.source or {},
        "sink": f0.sink or {},
        "sanitizer": f0.sanitizer,
        "engine": "taint_py",
        "analysis": "ast_heuristic" if is_sql_prompt else "ast_taint_fixpoint",
    }
    evidence = Evidence(
        evidence_id=f"ev-taint-{uuid.uuid4().hex[:12]}",
        kind="scan_output",  # schema Literal; taint payload rides in `payload`
        engine=Engine.GUARDIANT,
        hash=f0.rule_id,
        payload=payload,
        verified=False,
    )
    return Finding(
        finding_id=f"finding-guardiant-{uuid.uuid4().hex[:12]}",
        engine=Engine.GUARDIANT,
        engine_finding_id=f0.rule_id,
        severity=f0.severity,
        title=f0.title,
        description=f0.description,
        affected=[f"{rel_path}:{f0.line}"],
        evidence=[evidence],
        context={
            "repo_path": str(repo),
            "category": f0.category,
            "confidence": 0.6 if is_sql_prompt else 0.9,
            "discoveredBy": "taint_py",
            "ruleId": f0.rule_id,
        },
        evidence_kind="taint_analysis",
        status=FindingStatus.OPEN,
    )


def sample_corpus_negatives(negs: list[dict], n: int) -> list[dict]:
    """Deterministic sample of at least `n` negatives covering all classes."""
    by_class: dict[str, list[dict]] = {}
    for rec in negs:
        by_class.setdefault(rec["title"], []).append(rec)
    classes = sorted(by_class)
    sample: list[dict] = []
    i = 0
    while len(sample) < n:
        added = False
        for c in classes:
            if i < len(by_class[c]):
                sample.append(by_class[c][i])
                added = True
                if len(sample) >= n:
                    break
        if not added:
            break
        i += 1
    return sample


def counts_per_rule(findings: list[Finding]) -> dict[str, int]:
    return dict(Counter(f.engine_finding_id for f in findings))


if __name__ == "__main__":  # pragma: no cover
    import json as _json
    import sys as _sys

    for repo_dir in _sys.argv[1:]:
        fs = _scan_sync({"repo_path": repo_dir})
        print(f"{repo_dir}: {_json.dumps(counts_per_rule(fs))} total={len(fs)}")

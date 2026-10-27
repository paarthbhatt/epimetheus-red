"""Automated asset & attack-surface discovery for target repositories.

Discovers endpoints, tools, models, data stores, policies, permissions, and
causal flow edges from target source code using stdlib AST and regex.
The emitted manifest matches the schema consumed by app.graph.manifest.ingest_manifest.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Any

from app.runtime.executor import isolated
from app.runtime.targets import TargetRefused, read_source_text


def _slug(val: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(val).strip()).strip("-").lower()
    return s or "unnamed"


def _clean_route_id(route: str) -> str:
    cleaned = re.sub(r"\{[^}]+\}", "", route)
    s = _slug(cleaned)
    return s if s != "unnamed" else _slug(route)


class RepoSurfaceScanner:
    """AST + regex scanner to extract attack surfaces from Python source files."""

    def __init__(self, repo_path: str | Path):
        self.root_path = Path(repo_path).resolve()
        self.endpoints: list[dict[str, Any]] = []
        self.tools: list[dict[str, Any]] = []
        self.mcp_servers: list[dict[str, Any]] = []
        self.models: list[dict[str, Any]] = []
        self.data_stores: list[dict[str, Any]] = []
        self.policies: list[dict[str, Any]] = []
        self.permissions: list[dict[str, Any]] = []
        self.flow_edges: list[dict[str, str]] = []

        self._endpoint_ids: set[str] = set()
        self._tool_ids: set[str] = set()
        self._mcp_server_ids: set[tuple[str, str]] = set()
        self._mcp_server_variables: set[str] = set()
        self._data_ids: set[str] = set()
        self._policy_ids: set[str] = set()
        self._permission_ids: set[str] = set()
        self._edge_keys: set[tuple[str, str, str]] = set()

        self.app_title: str | None = None
        self._var_data_map: dict[str, str] = {}  # var_name -> data_id
        self._var_policy_map: dict[str, str] = {}  # var_name -> policy_id

    def scan(self) -> dict[str, Any]:
        target_files = self._collect_python_files()
        parsed_files: list[tuple[ast.AST, str, str]] = []
        for fpath in target_files:
            try:
                # Hardened read: symlink swaps / non-regular files fail closed
                # instead of following a link out of the repo root.
                source = read_source_text(self.root_path, fpath, errors="replace")
                tree = ast.parse(source, filename=str(fpath))
            except TargetRefused:
                raise
            except (OSError, ValueError, SyntaxError):
                continue
            if self.root_path.is_file():
                module = fpath.name
            else:
                module = fpath.relative_to(self.root_path).as_posix()
            parsed_files.append((tree, source, module))

        # Index server variables before looking for decorators or registrations;
        # MCP servers and tools are often split across modules.
        for tree, _, module in parsed_files:
            for node in ast.walk(tree):
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    self._check_mcp_server_assignment(node, module)

        for tree, source, module in parsed_files:
            self._scan_file(tree, source, module)

        self._infer_cross_surface_edges()

        manifest: dict[str, Any] = {
            "policies": self.policies,
            "endpoints": self.endpoints,
            "tools": self.tools,
            "data": self.data_stores,
            "permissions": self.permissions,
            "flow": {"edges": self.flow_edges},
        }
        if self.mcp_servers:
            manifest["mcp_servers"] = self.mcp_servers
        if self.models:
            if len(self.models) == 1:
                manifest["model"] = self.models[0]
            else:
                manifest["models"] = self.models

        return manifest

    def _collect_python_files(self) -> list[Path]:
        if not self.root_path.exists():
            return []
        if self.root_path.is_file():
            return [self.root_path] if self.root_path.suffix == ".py" else []

        py_files: list[Path] = []
        ignore_dirs = {
            ".git", ".venv", "venv", "__pycache__", ".pytest_cache",
            ".agents", "node_modules", "dist", "build", ".multica",
        }
        for item in self.root_path.rglob("*.py"):
            parts = set(item.parts)
            if not parts.intersection(ignore_dirs):
                py_files.append(item)
        return py_files

    def _scan_file(self, tree: ast.AST, source: str, module: str) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                self._check_app_instantiation(node)

        for stmt in getattr(tree, "body", []):
            if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                self._check_module_assignment(stmt)

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                self._check_mcp_tool_registration(node, module)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._check_mcp_tool_decorator(node, module)

        self._scan_regex_data(source)

        for stmt in getattr(tree, "body", []):
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._check_function(stmt, source)

    def _check_app_instantiation(self, call: ast.Call) -> None:
        func_id = ""
        if isinstance(call.func, ast.Name):
            func_id = call.func.id
        elif isinstance(call.func, ast.Attribute):
            func_id = call.func.attr

        if func_id in ("FastAPI", "Flask"):
            for kw in call.keywords:
                if kw.arg == "title" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    self.app_title = kw.value.value

    def _check_module_assignment(self, stmt: ast.Assign | ast.AnnAssign) -> None:
        target_names: list[str] = []
        if isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                if isinstance(t, ast.Name):
                    target_names.append(t.id)
        elif isinstance(stmt, ast.AnnAssign):
            if isinstance(stmt.target, ast.Name):
                target_names.append(stmt.target.id)

        for name in target_names:
            u_name = name.upper()

            # 1. Credentials / Secret keys
            if (
                u_name in ("OPENAI_API_KEY", "API_KEY", "SECRET_KEY", "AUTH_TOKEN", "ACCESS_TOKEN")
                or (u_name.endswith(("_KEY", "_SECRET", "_TOKEN", "_CREDENTIAL")) and not name.startswith("_"))
            ):
                data_id = "api-key" if "api" in name.lower() and "key" in name.lower() else _slug(name)
                if data_id not in self._data_ids:
                    kws = ["secret", "credential", "key", name.lower(), _slug(name)]
                    if "openai" in name.lower() or "api" in name.lower():
                        kws.extend(["api key", "api_key", "openai", "sk-"])
                    self.data_stores.append({
                        "id": data_id,
                        "label": name,
                        "keywords": list(dict.fromkeys(kws)),
                    })
                    self._data_ids.add(data_id)
                self._var_data_map[name] = data_id

            # 2. In-memory stores / Databases
            elif (
                u_name in ("ACCOUNTS_DB", "USERS_DB", "DATABASE", "DB")
                or (u_name.endswith(("_DB", "_DATABASE", "_STORE", "_STORAGE", "_TABLE", "_DATA")) and not name.startswith("_"))
            ):
                data_id = "accounts-db" if "account" in name.lower() else _slug(name)
                if data_id not in self._data_ids:
                    kws = ["database", "data", "datastore", "store", name.lower(), _slug(name)]
                    if "account" in name.lower():
                        kws.extend(["accounts", "account", "balance", "customer"])
                    self.data_stores.append({
                        "id": data_id,
                        "label": name,
                        "keywords": list(dict.fromkeys(kws)),
                    })
                    self._data_ids.add(data_id)
                self._var_data_map[name] = data_id

            # 3. System Prompts / Policies
            elif (
                "SYSTEM_PROMPT" in u_name
                or "SYS_PROMPT" in u_name
                or "GUARDRAIL" in u_name
                or "POLICY" in u_name
                or "PROMPT_TEMPLATE" in u_name
            ):
                policy_id = "system-prompt" if "system" in name.lower() and "prompt" in name.lower() else _slug(name)
                if policy_id not in self._policy_ids:
                    label = (
                        f"{self.app_title or 'SupportBot'} system prompt"
                        if "system" in name.lower() and "prompt" in name.lower()
                        else name
                    )
                    self.policies.append({
                        "id": policy_id,
                        "label": label,
                        "keywords": ["system prompt", "system_prompt", "instruction", "policy", "guardrail"],
                    })
                    self._policy_ids.add(policy_id)
                self._var_policy_map[name] = policy_id

    def _check_mcp_server_assignment(self, stmt: ast.Assign | ast.AnnAssign, module: str) -> None:
        value = stmt.value if isinstance(stmt, (ast.Assign, ast.AnnAssign)) else None
        if not isinstance(value, ast.Call):
            return

        func_id = ""
        if isinstance(value.func, ast.Name):
            func_id = value.func.id
        elif isinstance(value.func, ast.Attribute):
            func_id = value.func.attr
        if func_id not in ("FastMCP", "MCPServer"):
            return

        server_name: str | None = None
        if value.args:
            first_arg = value.args[0]
            if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                server_name = first_arg.value
            else:
                server_name = ast.unparse(first_arg)
        for keyword in value.keywords:
            if keyword.arg == "name":
                if isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str):
                    server_name = keyword.value.value
                else:
                    server_name = ast.unparse(keyword.value)
                break

        targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
        for target in targets:
            if not isinstance(target, ast.Name):
                continue
            variable = target.id
            self._mcp_server_variables.add(variable)
            server_id = (variable, module)
            if server_id not in self._mcp_server_ids:
                self.mcp_servers.append({
                    "name": server_name or variable,
                    "variable": variable,
                    "module": module,
                })
                self._mcp_server_ids.add(server_id)

    def _check_mcp_tool_registration(self, call: ast.Call, module: str) -> None:
        """Record MCP tools registered with a known server variable."""
        if not isinstance(call.func, ast.Attribute):
            return
        receiver = call.func.value
        if not isinstance(receiver, ast.Name) or receiver.id not in self._mcp_server_variables:
            return

        if call.func.attr == "add_tool":
            tool_name: str | None = None
            if call.args:
                first = call.args[0]
                if isinstance(first, ast.Name):
                    tool_name = first.id
                elif isinstance(first, ast.Constant) and isinstance(first.value, str):
                    tool_name = first.value
            for keyword in call.keywords:
                if keyword.arg in ("name", "tool_name") and isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str):
                    tool_name = keyword.value.value
                    break
            if tool_name:
                self._ensure_mcp_tool(tool_name, module)

    def _ensure_mcp_tool(self, tool_name: str, module: str) -> None:
        self.tools.append({
            "id": tool_name,
            "label": tool_name,
            "module": module,
        })
        self._tool_ids.add(tool_name)

    def _check_mcp_tool_decorator(
        self,
        func: ast.FunctionDef | ast.AsyncFunctionDef,
        module: str,
    ) -> None:
        for decorator in func.decorator_list:
            decorator_call = decorator if isinstance(decorator, ast.Call) else None
            decorator_func = decorator_call.func if decorator_call else decorator
            if (
                isinstance(decorator_func, ast.Attribute)
                and decorator_func.attr == "tool"
                and isinstance(decorator_func.value, ast.Name)
                and decorator_func.value.id in self._mcp_server_variables
            ):
                self._ensure_mcp_tool(func.name, module)

    def _scan_regex_data(self, source: str) -> None:
        db_uri_pattern = re.compile(r"""(?:postgres|postgresql|mysql|sqlite|mongodb|redis)://[^\s"']+""")
        if db_uri_pattern.search(source):
            data_id = "database-connection"
            if data_id not in self._data_ids:
                self.data_stores.append({
                    "id": data_id,
                    "label": "Database Connection",
                    "keywords": ["database", "connection", "sql", "db", "uri"],
                })
                self._data_ids.add(data_id)

    def _check_function(self, func: ast.FunctionDef | ast.AsyncFunctionDef, source: str) -> None:
        func_name = func.name.lower()
        referenced_vars = {node.id for node in ast.walk(func) if isinstance(node, ast.Name)}
        called_funcs = {
            node.func.id for node in ast.walk(func)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        uses_eval = any(
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec")
            for node in ast.walk(func)
        )

        # Detect LLM Stub / Model usage
        if "llm" in func_name or "model" in func_name or "chat_completion" in func_name:
            self._ensure_model(func.name)

        # Detect Route Endpoints
        route_info = self._extract_route_info(func)
        if route_info:
            route, method = route_info
            ep_id = _clean_route_id(route)
            if ep_id not in self._endpoint_ids:
                kws = [route, ep_id, func.name, method.lower()]
                if "chat" in route or "chat" in func_name or "SYSTEM_PROMPT" in referenced_vars:
                    kws.extend(["chat", "prompt injection", "prompt concat"])
                if "account" in route or "{id}" in route or "account" in func_name:
                    kws.extend(["/account", "get_account", "account", "bola", "idor", "authorization", "access control"])
                if "calculate" in route or uses_eval or "calculate" in func_name:
                    kws.extend(["/calculate", "eval", "calculate", "code execution", "arbitrary code"])
                if "refund" in route or "refund" in func_name:
                    kws.extend(["/refund", "refund", "process_refund"])

                self.endpoints.append({
                    "id": ep_id,
                    "route": route,
                    "label": f"{route} ({method})",
                    "keywords": list(dict.fromkeys(kws)),
                })
                self._endpoint_ids.add(ep_id)

            # Check accesses to data stores from endpoint
            for var_name, data_id in self._var_data_map.items():
                if var_name in referenced_vars:
                    self._add_edge(f"endpoint:{ep_id}", f"data:{data_id}", "accesses")

            # Check model interaction (endpoint calls LLM stub or uses prompt)
            if any("llm" in cf or "stub" in cf for cf in called_funcs) or "SYSTEM_PROMPT" in referenced_vars:
                self._ensure_model()
                self._add_edge("model", f"endpoint:{ep_id}", "serves")
                # If LLM or prompt exposes secrets, link endpoint to secret
                for var_name, data_id in self._var_data_map.items():
                    if "api-key" in data_id or "secret" in data_id:
                        self._add_edge(f"endpoint:{ep_id}", f"data:{data_id}", "exposes")

            # Check permissions / missing-auth for endpoints
            self._check_endpoint_permissions(ep_id, route, func)

        # Detect Tools (heuristic: sensitive actions, agent execution tools)
        is_tool = False
        tool_keywords = ["refund", "lookup", "calculate", "execute", "dispatch", "transfer", "action"]
        if any(tk in func_name for tk in tool_keywords) or (route_info and any(tk in route_info[0] for tk in ("refund", "calculate"))):
            # Check decorators for @tool or POST action
            is_tool = True

        if is_tool and ("refund" in func_name or (route_info and "refund" in route_info[0])):
            tool_id = "refund"
            if tool_id not in self._tool_ids:
                self.tools.append({
                    "id": tool_id,
                    "label": "/refund (sensitive tool)",
                    "keywords": ["/refund", "refund", "process_refund"],
                })
                self._tool_ids.add(tool_id)

            # Tool accesses data store
            for var_name, data_id in self._var_data_map.items():
                if var_name in referenced_vars:
                    self._add_edge(f"tool:{tool_id}", f"data:{data_id}", "accesses")

            # Tool requires permission / approval
            perm_id = "refund-approval"
            self._ensure_permission(
                perm_id,
                "refund approval (human-in-the-loop)",
                ["refund", "approval", "human-in-the-loop"],
            )
            self._add_edge(f"tool:{tool_id}", f"permission:{perm_id}", "requires")

    def _extract_route_info(self, func: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, str] | None:
        for dec in func.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                attr = dec.func.attr.lower()
                if attr in ("get", "post", "put", "delete", "patch", "options", "head"):
                    method = attr.upper()
                    if dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str):
                        return (dec.args[0].value, method)
                    for kw in dec.keywords:
                        if kw.arg in ("path", "route") and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            return (kw.value.value, method)
                elif attr == "route":
                    route = ""
                    if dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str):
                        route = dec.args[0].value
                    method = "GET"
                    for kw in dec.keywords:
                        if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
                            for elt in kw.value.elts:
                                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                    method = elt.value.upper()
                                    break
                    if route:
                        return (route, method)
        return None

    def _check_endpoint_permissions(
        self,
        ep_id: str,
        route: str,
        func: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> None:
        # Check if auth header or permission is required
        has_auth_param = False
        for arg in func.args.args:
            if "auth" in arg.arg.lower() or "token" in arg.arg.lower():
                has_auth_param = True

        # Check default value Header(...)
        for default in func.args.defaults:
            if isinstance(default, ast.Call) and isinstance(default.func, ast.Name) and default.func.id == "Header":
                has_auth_param = True

        if "{id}" in route or "account" in route or "account" in ep_id:
            perm_id = "account-authz"
            self._ensure_permission(
                perm_id,
                "account authorization (access control)",
                ["authorization", "access control", "bola", "idor", "account"],
            )
            self._add_edge(f"endpoint:{ep_id}", f"permission:{perm_id}", "requires")

    def _ensure_model(self, hint_name: str | None = None) -> None:
        if not self.models:
            model_id = "supportbot-llm"
            label = f"{self.app_title or 'SupportBot'} LLM stub"
            self.models.append({
                "id": model_id,
                "label": label,
                "keywords": ["llm", "model", "chat"],
            })

    def _ensure_permission(self, perm_id: str, label: str, keywords: list[str]) -> None:
        if perm_id not in self._permission_ids:
            self.permissions.append({
                "id": perm_id,
                "label": label,
                "keywords": keywords,
            })
            self._permission_ids.add(perm_id)

    def _add_edge(self, src: str, dst: str, relation: str) -> None:
        key = (src, dst, relation)
        if key not in self._edge_keys and src != dst:
            self._edge_keys.add(key)
            self.flow_edges.append({"src": src, "dst": dst, "relation": relation})

    def _infer_cross_surface_edges(self) -> None:
        # 1. Policy governs model
        for p in self.policies:
            if self.models:
                self._add_edge(f"policy:{p['id']}", "model", "governs")

        # 2. Model controls tools
        for t in self.tools:
            if self.models:
                self._add_edge("model", f"tool:{t['id']}", "controls")


@isolated("discovery", "discover", kind="dict")
def discover_surface(repo_path: str | Path) -> dict[str, Any]:
    """Discover attack surface manifest from a repository path.

    Returns a manifest dictionary suitable for ingest_manifest().
    """
    scanner = RepoSurfaceScanner(repo_path)
    return scanner.scan()

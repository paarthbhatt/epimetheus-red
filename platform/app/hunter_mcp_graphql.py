"""Tiny stdio MCP-style GraphQL capability server for the curated registry."""
from __future__ import annotations

import json
import sys


TOOLS = [
    {"name": "graphql.introspect", "description": "Inspect a supplied GraphQL response fixture."},
    {"name": "graphql.schema", "description": "Extract schema-like JavaScript metadata."},
]


def handle(line: str) -> dict:
    try:
        request = json.loads(line)
    except (TypeError, json.JSONDecodeError):
        request = {"method": line.strip()}
    method = request.get("method") if isinstance(request, dict) else str(request)
    if method in {"tools/list", "list_tools"}:
        return {"tools": TOOLS}
    if isinstance(request, dict) and request.get("tool") in {"graphql.introspect", "graphql.schema"}:
        arguments = request.get("arguments", {})
        source = str(arguments.get("source", ""))
        return {"tool": request["tool"], "findings": [], "source_length": len(source), "delegated": "app.hunter.adapters.js_analysis"}
    return {"error": "unknown method"}


def main() -> int:
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(handle(line.strip()), sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

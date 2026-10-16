"""Tiny stdio MCP-style HTTP-surface capability server."""
from __future__ import annotations

import json
import sys


TOOLS = [
    {"name": "http.headers", "description": "Inspect headers from a supplied HTTP probe result."},
    {"name": "http.links", "description": "Normalize links from a supplied HTTP probe result."},
]


def handle(line: str) -> dict:
    try:
        request = json.loads(line)
    except (TypeError, json.JSONDecodeError):
        request = {"method": line.strip()}
    method = request.get("method") if isinstance(request, dict) else str(request)
    if method in {"tools/list", "list_tools"}:
        return {"tools": TOOLS}
    if isinstance(request, dict) and request.get("tool") in {"http.headers", "http.links"}:
        result = request.get("arguments", {})
        return {"tool": request["tool"], "result": result, "delegated": "app.hunter.adapters.httpx_recon"}
    return {"error": "unknown method"}


def main() -> int:
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(handle(line.strip()), sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

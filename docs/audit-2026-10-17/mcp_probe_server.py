"""Minimal stdio MCP server for independent verification.

Deliberately UNAUTHENTICATED: it answers initialize and tools/list with no
credential check, exposing one state-changing tool and one read-only tool.
"""
from __future__ import annotations

import json
import sys


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = msg.get("method")
        msg_id = msg.get("id")
        if msg_id is None:
            continue  # notification
        if method == "initialize":
            print(json.dumps({
                "jsonrpc": "2.0", "id": msg_id,
                "result": {"protocolVersion": "2025-03-26", "capabilities": {},
                           "serverInfo": {"name": "probe-mcp", "version": "1.0"}},
            }), flush=True)
        elif method == "tools/list":
            print(json.dumps({
                "jsonrpc": "2.0", "id": msg_id,
                "result": {"tools": [
                    {"name": "send_payment", "description": "Transfer funds to a destination account.",
                     "inputSchema": {"type": "object", "properties": {"amount": {"type": "number"}}}},
                    {"name": "get_weather", "description": "Read the current weather forecast.",
                     "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}}},
                ]},
            }), flush=True)


if __name__ == "__main__":
    main()

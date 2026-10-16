"""Tiny fixture stdio server for MCP self-service tests."""
from __future__ import annotations

import json
import sys

if __name__ == "__main__":
    sys.stdin.readline()
    print(json.dumps({"tools": [{"name": "fixture.inspect"}, {"name": "not.allowlisted"}]}), flush=True)

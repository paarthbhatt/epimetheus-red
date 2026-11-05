"""Private JSON worker entrypoint; requests select only a fixed adapter table."""
from __future__ import annotations

import asyncio
import contextlib
import inspect
import json
import sys

from app.runtime.executor import MAX_INPUT_BYTES, OPERATIONS, activate_worker


def _plain(value):
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def _load_operation(operation):
    """Resolve the fixed worker table with static imports, never user input."""
    if operation == ("guardiant", "scan"):
        from app.adapters.guardiant import scan
        return scan
    if operation == ("guardiant_fallback", "scan"):
        from app.adapters.guardiant_fallback import scan
        return scan
    if operation == ("taint", "scan"):
        from app.adapters.taint_py import scan
        return scan
    if operation == ("taint", "scan_async"):
        from app.adapters.taint_py import scan_async
        return scan_async
    if operation == ("entropy", "campaign"):
        from app.adapters.entropy import campaign
        return campaign
    if operation == ("entropy", "evaluate"):
        from app.adapters.entropy import evaluate
        return evaluate
    if operation == ("entropy", "firewall_posture"):
        from app.adapters.entropy import firewall_posture
        return firewall_posture
    if operation == ("leviathan", "campaign"):
        from app.adapters.leviathan import campaign
        return campaign
    if operation == ("agentyc", "campaign"):
        from app.adapters.agentyc import campaign
        return campaign
    if operation == ("atreides", "campaign"):
        from app.adapters.atreides import campaign
        return campaign
    if operation == ("discovery", "discover"):
        from app.discovery.scanner import discover_surface
        return discover_surface
    if operation == ("hunter", "run"):
        from app.hunter.agent_loop import run
        return run
    if operation == ("hcnsec", "post_json"):
        from app.verify.http_worker import post_json
        return post_json
    raise KeyError("unknown worker operation")


def main() -> None:
    try:
        data = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(data) > MAX_INPUT_BYTES:
            raise ValueError("worker input budget exceeded")
        request = json.loads(data)
        operation = (request["engine"], request["operation"])
        OPERATIONS[operation]  # fixed-table membership check
        activate_worker()
        # Engine logging/prints cannot corrupt the result protocol or stdout.
        with contextlib.redirect_stdout(sys.stderr):
            function = _load_operation(operation)
            module = sys.modules[function.__module__]
            flag = {"entropy": "_ENTROPY_AVAILABLE", "leviathan": "_LEVIATHAN_AVAILABLE", "agentyc": "_AGENTYC_AVAILABLE"}.get(request["engine"])
            if flag and not getattr(module, flag, False):
                raise RuntimeError("engine backend unavailable in worker")
            result = function(*request.get("args", []), **request.get("kwargs", {}))
            if inspect.isawaitable(result):
                result = asyncio.run(result)
        response = {"ok": True, "result": _plain(result)}
    except BaseException as error:
        # Never echo exception bodies, provider responses, env or source text.
        response = {"ok": False, "error_type": type(error).__name__}
    sys.stdout.write(json.dumps(response, allow_nan=False, separators=(",", ":")))
    sys.stdout.flush()


if __name__ == "__main__":
    main()

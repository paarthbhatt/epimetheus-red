"""Private JSON worker entrypoint; requests select only a fixed adapter table."""
from __future__ import annotations

import asyncio
import contextlib
import importlib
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


def main() -> None:
    try:
        data = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(data) > MAX_INPUT_BYTES:
            raise ValueError("worker input budget exceeded")
        request = json.loads(data)
        operation = (request["engine"], request["operation"])
        module_name, function_name = OPERATIONS[operation]
        activate_worker()
        # Engine logging/prints cannot corrupt the result protocol or stdout.
        with contextlib.redirect_stdout(sys.stderr):
            module = importlib.import_module(module_name)
            flag = {"entropy": "_ENTROPY_AVAILABLE", "leviathan": "_LEVIATHAN_AVAILABLE", "agentyc": "_AGENTYC_AVAILABLE"}.get(request["engine"])
            if flag and not getattr(module, flag, False):
                raise RuntimeError("engine backend unavailable in worker")
            function = getattr(module, function_name)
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

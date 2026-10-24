"""Private, trusted HTTP transport worker; credentials arrive only on stdin.

This worker is not an untrusted-code sandbox. Its parent enforces the hard
wall-clock lifetime and process-group cleanup. Never print request data.
"""
from __future__ import annotations

import json
import socket
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit

_MAX_BYTES = 1_000_000


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirect must not carry the provider credential to a new origin.
        return None


def main() -> None:
    try:
        raw = sys.stdin.buffer.read(_MAX_BYTES + 1)
        if len(raw) > _MAX_BYTES:
            raise ValueError("request too large")
        data = json.loads(raw)
        parts = urlsplit(data["url"])
        if (parts.scheme != "https" or not parts.hostname or parts.username
                or parts.password or parts.query or parts.fragment):
            raise ValueError("HTTPS provider URL without embedded credentials required")
        request = urllib.request.Request(
            data["url"], data=json.dumps(data["payload"]).encode("utf-8"),
            headers=data["headers"], method="POST",
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        with opener.open(request, timeout=data["timeout"]) as response:
            body = response.read(_MAX_BYTES + 1)
        if len(body) > _MAX_BYTES:
            raise ValueError("response too large")
        result = {"ok": True, "response": json.loads(body)}
    except urllib.error.HTTPError as exc:
        result = {"ok": False, "error": f"HTTP {exc.code}"}
    except (TimeoutError, socket.timeout):
        result = {"ok": False, "error": "HTTP socket timeout"}
    except urllib.error.URLError:
        result = {"ok": False, "error": "HTTP connection failed"}
    except Exception:
        # Do not echo source text, URLs, headers, prompts, or credentials.
        result = {"ok": False, "error": "invalid HTTP transport request or response"}
    sys.stdout.write(json.dumps(result))
    sys.stdout.flush()


if __name__ == "__main__":
    main()

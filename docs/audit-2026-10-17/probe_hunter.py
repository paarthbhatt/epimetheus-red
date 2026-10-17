"""Independent Hunter probes.

1. Safety: the scope guard must refuse loopback/private/link-local targets.
2. Latent bug: the full_autonomy=False branch of agent_loop.run() references the
   loop variable `finding`, which is unbound when nuclei yields no findings.
"""
from __future__ import annotations

import asyncio
import sys
import traceback
from types import SimpleNamespace

sys.path.insert(0, "/home/batman/company/intel/epimetheus-red/platform")

from app.hunter.scope_guard import ScopeGuard, ScopePolicy  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def probe_scope() -> None:
    print("\n--- HUNTER SCOPE GUARD: must refuse local/private targets ---")
    guard = ScopeGuard(ScopePolicy(allowed_hosts={"example.com"}, allowed_schemes={"https"}))
    cases = [
        ("https://127.0.0.1/admin", False, "loopback IPv4"),
        ("https://localhost/admin", False, "localhost name"),
        ("https://169.254.169.254/latest/meta-data/", False, "cloud metadata (link-local)"),
        ("https://10.0.0.5/", False, "private 10/8"),
        ("https://192.168.1.1/", False, "private 192.168/16"),
        ("http://example.com/", False, "http scheme not allowed"),
        ("https://evil.example.net/", False, "off-scope host"),
        ("https://example.com/", True, "in-scope exact host"),
    ]
    for url, expected, label in cases:
        d = guard.check(url)
        check(f"scope {label}: {'allowed' if expected else 'denied'}",
              d.allowed is expected, f"{url} -> {d.reason}")


async def probe_full_autonomy_bug() -> None:
    print("\n--- HUNTER agent_loop.run() with full_autonomy=False (empty binaries dir) ---")
    from app.hunter import agent_loop

    fake_policy = SimpleNamespace(full_autonomy=False, vector="authz", mcp_selfserve=False)
    fake_guard = SimpleNamespace(
        policy=fake_policy,
        check=lambda url: SimpleNamespace(allowed=True, reason="SCOPE ALLOWED: probe"),
        acquire=lambda host: True,
        receipt=lambda url, decision: {
            "url": url, "decision": True, "reason": "SCOPE ALLOWED: probe",
        },
    )
    try:
        res = await agent_loop.run(
            "https://example.com",
            out_dir="/tmp/hunter-probe-out",
            scope_guard=fake_guard,
            binaries_dir="/tmp/empty-bin-dir",
        )
        check("full_autonomy=False path completes without raising", True,
              f"returned {type(res).__name__} len={len(res)}")
    except NameError as exc:
        check("full_autonomy=False path completes without raising", False,
              f"NameError: {exc}")
    except Exception as exc:
        check("full_autonomy=False path completes without raising", False,
              f"{type(exc).__name__}: {exc}")


async def main() -> None:
    probe_scope()
    try:
        await probe_full_autonomy_bug()
    except Exception:
        check("hunter probe crashed", False, traceback.format_exc().splitlines()[-1])
    print("\n" + "=" * 70)
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"HUNTER PROBES: {passed}/{len(RESULTS)} PASSED")
    for name, ok, detail in RESULTS:
        if not ok:
            print(f"  FAILED: {name} — {detail}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())

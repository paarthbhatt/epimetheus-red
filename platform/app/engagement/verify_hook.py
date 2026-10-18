"""Verify-backend resolution for the engagement loop (BRIEF-VERIFY-WIRE).

The engagement loop must run the SAME verification code path as
``run_lifecycle`` (app/lifecycle.py -> run_campaign(verify=True, ...) ->
app/verify/verifier.verify_findings with the HCNSEC backend). The only
engagement-specific piece is *backend resolution from the environment*:

- ``VERIFY_BACKEND`` names the backend to use. ``hcnsec`` (the only
  implemented value today) builds ``HcnsecBackend`` strictly from the
  ``HCNSEC_BASE_URL`` / ``HCNSEC_API_KEY`` / ``HCNSEC_MODEL`` env, exactly
  like the campaign runner's own fallback does.
- ``VERIFY_BACKEND`` unset/empty -> return None: the caller passes
  ``verify_backend=None`` into ``run_campaign(verify=True)``, which then
  either falls back to its own HcnsecBackend(env) attempt or records an
  honest ``summary['verify']['skipped'] = True``. Never a fake verdict.

Returns None (never raises): a misconfigured backend must degrade to the
honest skip path, never crash or stall an engagement.
"""
from __future__ import annotations

import os
from typing import Any

VERIFY_BACKEND_ENV = "VERIFY_BACKEND"


def resolve_verify_backend() -> Any | None:
    """Return a VerifierBackend instance per VERIFY_BACKEND env, or None."""
    name = (os.environ.get(VERIFY_BACKEND_ENV) or "").strip().lower()
    if not name:
        return None
    if name == "hcnsec":
        try:
            try:
                from app.verify.llm_verifier import HcnsecBackend
            except ImportError:  # pragma: no cover - direct-script fallback
                from verify.llm_verifier import HcnsecBackend
            return HcnsecBackend()
        except Exception:
            # Env incomplete (HCNSEC_BASE_URL/HCNSEC_API_KEY): skip cleanly,
            # mirroring the campaign runner's own backend fallback.
            return None
    # Unknown backend name: honest skip rather than silently using a
    # different backend than the operator asked for.
    return None

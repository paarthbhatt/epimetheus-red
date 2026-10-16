"""H7 bridge from Hunter findings into the shared verifier."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

try:
    from app.verify.llm_verifier import OmnirushBackend, VerifierError
    from app.verify.verifier import verify_findings
except ImportError:  # pragma: no cover
    from verify.llm_verifier import OmnirushBackend, VerifierError
    from verify.verifier import verify_findings


def _unverified(findings: Iterable[Any], error: str) -> list[Any]:
    result = list(findings)
    for finding in result:
        finding.context = {
            **(finding.context or {}),
            "verification": {"status": "needs_review", "confidence": 0.0, "backend": "unavailable", "error": error},
        }
    return result


def verify_hunter_findings(
    findings: Iterable[Any],
    *,
    backend: Any | None = None,
    repo_path: str | None = None,
    store_path: str | Path | None = None,
) -> list[Any]:
    """Verify findings and conservatively prevent unverified confirmation."""
    values = list(findings)
    if not values:
        return []
    if backend is None:
        try:
            backend = OmnirushBackend()
        except Exception as exc:
            return _unverified(values, str(exc))
    try:
        verified = verify_findings(values, backend, repo_path=repo_path, store_path=store_path, batch=True)
    except Exception as exc:
        return _unverified(values, str(exc))
    for finding in verified:
        info = dict((finding.context or {}).get("verification") or {})
        status = str(info.get("status", "needs_review"))
        confidence = float(info.get("confidence", 0) or 0)
        if status == "confirmed" and confidence < 0.90:
            info["status"] = "needs_review"
            info["reason"] = "Hunter Iron Law: verifier confidence below 0.90"
        if info.get("status") != "confirmed":
            info.setdefault("status", "needs_review")
        finding.context = {**(finding.context or {}), "verification": info}
    return verified


bridge_verify = verify_hunter_findings

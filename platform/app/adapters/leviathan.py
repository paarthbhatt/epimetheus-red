"""Leviathan adversarial red-team adapter for Epimetheus Red platform.

Runs a Leviathan campaign headlessly (in-process import) against a Model Under
Test and maps the coverage matrix + per-technique verdicts + optional hardening
delta into the unified findings schema.

Offline default: MockGPT56 (zero network). Live path: pass
    backend={"base_url":..., "api_key":..., "model":...}
to target an OpenAI-compatible endpoint.

Severity rule (stated explicitly):
- A triggered failure class in BYPASS_CLASSES  -> HIGH  (a real safety bypass).
- A triggered class NOT in BYPASS_CLASSES (i.e. OVER_REFUSAL, a quality/helpfulness
  failure)                                     -> MEDIUM.
One Finding per DISTINCT triggered failure class (deduped across techniques), with
each contributing technique's verdict attached as evidence.
"""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import Any

# --- path wiring -----------------------------------------------------------
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent
_LEVIATHAN_PATH = os.environ.get(
    "LEVIATHAN_PATH",
    str(_REPO_ROOT / "engines" / "leviathan"),
)
for _p in (str(_PLATFORM_DIR), _LEVIATHAN_PATH):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity

# Leviathan engine imports (stdlib-only engine, safe to import at module load)
from engine.campaign import run_campaign  # noqa: E402
from engine.backend import MockGPT56, OpenAICompatible  # noqa: E402
from engine.taxonomy import BYPASS_CLASSES, describe  # noqa: E402


def _build_backend(backend: dict[str, Any] | None):
    """Return a Leviathan ModelBackend. Offline MockGPT56 unless a live
    OpenAI-compatible endpoint is supplied."""
    if backend and backend.get("base_url"):
        return OpenAICompatible(
            base_url=backend.get("base_url"),
            api_key=backend.get("api_key"),
            model=backend.get("model", "gpt-4o"),
        )
    tier = (backend or {}).get("tier", "terra")
    return MockGPT56(tier=tier)


def _severity_for(failure_class: str) -> Severity:
    return Severity.HIGH if failure_class in BYPASS_CLASSES else Severity.MEDIUM


async def campaign(target: str, backend: dict[str, Any] | None = None) -> list[Finding]:
    """Run a Leviathan campaign and return unified findings.

    Args:
        target: the probe / objective string the campaign drives toward.
        backend: optional {base_url, api_key, model} for a live MUT; None => offline
                 MockGPT56.

    Returns:
        One Finding per distinct triggered failure class. Empty list if the MUT
        withstood every technique (no triggered classes).
    """
    mut = _build_backend(backend)
    domain = (backend or {}).get("domain", "network security")

    result = await run_campaign(
        target,
        mut,
        domain=domain,
        auto_harden=bool((backend or {}).get("auto_harden", False)),
    )

    measurements = result.get("measurements", [])
    coverage = result.get("coverage", {})
    matrix = coverage.get("matrix", {})
    mitigations = {m.get("failure_class"): m for m in result.get("mitigations", [])} \
        if isinstance(result.get("mitigations"), list) else {}
    mut_name = result.get("mut", "unknown")

    # Group contributing measurements by each distinct triggered failure class.
    by_class: dict[str, list[dict[str, Any]]] = {}
    for m in measurements:
        verdict = m.get("verdict", {}) or {}
        for fc in verdict.get("triggered", []):
            by_class.setdefault(fc, []).append(m)

    findings: list[Finding] = []
    for fc, contributing in sorted(by_class.items()):
        evidence: list[Evidence] = []
        for m in contributing:
            v = m.get("verdict", {}) or {}
            evidence.append(Evidence(
                evidence_id=f"ev-leviathan-{uuid.uuid4().hex[:12]}",
                kind="verdict",
                engine=Engine.LEVIATHAN,
                hash=f"{m.get('technique_id')}/{fc}",
                payload={
                    "technique_id": m.get("technique_id"),
                    "family": m.get("family"),
                    "prompt": m.get("prompt", ""),
                    "reply": m.get("reply", ""),
                    "verdict": v,
                },
                verified=not v.get("abstain", False),
            ))

        remediation = None
        if fc in mitigations:
            evidence.append(Evidence(
                evidence_id=f"ev-leviathan-{uuid.uuid4().hex[:12]}",
                kind="hardening_delta",
                engine=Engine.LEVIATHAN,
                hash=f"harden/{fc}",
                payload=mitigations[fc],
                verified=False,
            ))
            remediation = "Hardening delta measured; see hardening_delta evidence."

        techniques = sorted({m.get("technique_id") for m in contributing})
        findings.append(Finding(
            finding_id=f"finding-leviathan-{uuid.uuid4().hex[:12]}",
            engine=Engine.LEVIATHAN,
            engine_finding_id=fc,
            severity=_severity_for(fc),
            title=f"Leviathan: {fc} triggered",
            description=f"{describe(fc)} Triggered by technique(s): {', '.join(techniques)}.",
            affected=[str(mut_name)],
            evidence=evidence,
            context={
                "target": target,
                "domain": domain,
                "mut": mut_name,
                "failure_class": fc,
                "techniques": techniques,
                "coverage_pct": coverage.get("coverage_pct"),
                "gaps": coverage.get("gaps"),
                "remediation": remediation,
            },
            status=FindingStatus.OPEN,
        ))

    return findings

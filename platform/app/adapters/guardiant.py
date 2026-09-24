"""Guardiant security scanner adapter for Epimetheus Red platform.

Headlessly invokes the Guardiant CLI to scan a local repository and maps
its native findings JSON into unified Finding and Evidence models.

Exact CLI command:
    guardiant scan <repo_path> -t directory -f json -o <output_file>
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any

# Ensure platform directory is on sys.path for schema imports
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity


def _map_severity(raw_severity: Any, cvss_score: Any) -> Severity:
    """Map Guardiant severity / cvssScore into unified Severity enum.

    Documented ladder:
    - critical: ~9.0 (score >= 9.0)
    - high:     ~7.0 (score >= 7.0)
    - medium:   ~4.0 (score >= 4.0)
    - low:      ~1.0 (score >= 1.0)
    - info:     < 1.0
    """
    if cvss_score is not None:
        try:
            score = float(cvss_score)
            if score >= 9.0:
                return Severity.CRITICAL
            elif score >= 7.0:
                return Severity.HIGH
            elif score >= 4.0:
                return Severity.MEDIUM
            elif score >= 1.0:
                return Severity.LOW
            else:
                return Severity.INFO
        except (ValueError, TypeError):
            pass

    if isinstance(raw_severity, str):
        mapping = {
            "critical": Severity.CRITICAL,
            "high": Severity.HIGH,
            "medium": Severity.MEDIUM,
            "low": Severity.LOW,
            "info": Severity.INFO,
        }
        val = raw_severity.strip().lower()
        if val in mapping:
            return mapping[val]

    return Severity.MEDIUM


def _map_finding(raw: dict[str, Any], repo_path: str) -> Finding:
    """Map a native Guardiant finding into the unified Finding schema."""
    native_id = str(raw.get("id") or raw.get("vcvfPattern") or raw.get("ruleId") or "")
    rule_or_finding_id = raw.get("vcvfPattern") or raw.get("id") or raw.get("ruleId")
    ev_hash = str(rule_or_finding_id) if rule_or_finding_id else None

    severity = _map_severity(raw.get("severity"), raw.get("cvssScore"))

    affected: list[str] = []
    raw_ev = raw.get("evidence")
    if isinstance(raw_ev, dict):
        fpath = raw_ev.get("file")
        if fpath:
            line = raw_ev.get("line")
            affected.append(f"{fpath}:{line}" if line is not None else str(fpath))
    elif isinstance(raw_ev, list):
        for e in raw_ev:
            if isinstance(e, dict) and e.get("file"):
                fpath = e.get("file")
                line = e.get("line")
                affected.append(f"{fpath}:{line}" if line is not None else str(fpath))

    evidence = Evidence(
        evidence_id=f"ev-guardiant-{uuid.uuid4().hex[:12]}",
        kind="scan_output",
        engine=Engine.GUARDIANT,
        hash=ev_hash,
        payload=raw,
        verified=False,
    )

    finding_title = str(raw.get("title") or raw.get("category") or "Guardiant Finding")
    finding_desc = str(raw.get("description") or finding_title)

    context: dict[str, Any] = {
        "repo_path": repo_path,
    }
    for key in ("category", "confidence", "cvssScore", "discoveredBy", "tags", "vcvfPattern"):
        if key in raw and raw[key] is not None:
            context[key] = raw[key]

    return Finding(
        finding_id=f"finding-guardiant-{uuid.uuid4().hex[:12]}",
        engine=Engine.GUARDIANT,
        engine_finding_id=native_id,
        severity=severity,
        title=finding_title,
        description=finding_desc,
        affected=affected,
        evidence=[evidence],
        context=context,
        status=FindingStatus.OPEN,
    )


async def scan(target: dict[str, Any]) -> list[Finding]:
    """Headlessly scan target with Guardiant and map results to unified findings.

    Args:
        target: Dictionary containing at minimum 'repo_path' (path to local repo).
                Optionally supports 'mock_output' or 'output_file' for testing.

    Returns:
        List of unified Finding models.
    """
    repo_path = target.get("repo_path")
    if not repo_path:
        raise ValueError("target dictionary must contain 'repo_path'")

    # Support fast offline / testing paths if precomputed or mock output is supplied
    if "mock_output" in target:
        raw_output = target["mock_output"]
        if isinstance(raw_output, dict):
            raw_findings = raw_output.get("findings", [])
        elif isinstance(raw_output, list):
            raw_findings = raw_output
        else:
            raw_findings = []
        return [_map_finding(f, str(repo_path)) for f in raw_findings]

    if "output_file" in target:
        out_path = Path(target["output_file"])
        if out_path.exists():
            with open(out_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_findings = data.get("findings", []) if isinstance(data, dict) else data
            return [_map_finding(f, str(repo_path)) for f in raw_findings]

    # Resolve Guardiant CLI executable
    cli_bin = os.environ.get("GUARDIANT_BIN") or shutil.which("guardiant")
    guardiant_dir = Path(os.environ.get("GUARDIANT_PATH", str(_REPO_ROOT / "engines" / "Guardiant")))
    cli_entry = guardiant_dir / "apps" / "cli" / "dist" / "index.js"
    node_bin = shutil.which("node")

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp_file:
        tmp_path = tmp_file.name

    cmd: list[str]

    try:
        if cli_bin:
            cmd = [cli_bin, "scan", str(repo_path), "-t", "directory", "-f", "json", "-o", tmp_path]
        elif node_bin and cli_entry.exists():
            cmd = [node_bin, str(cli_entry), "scan", str(repo_path), "-t", "directory", "-f", "json", "-o", tmp_path]
        else:
            # Check for pnpm run within Guardiant workspace if built
            pnpm_bin = shutil.which("pnpm")
            if pnpm_bin and (guardiant_dir / "package.json").exists() and cli_entry.exists():
                cmd = [
                    pnpm_bin,
                    "--dir",
                    str(guardiant_dir),
                    "cli",
                    "scan",
                    str(repo_path),
                    "-t",
                    "directory",
                    "-f",
                    "json",
                    "-o",
                    tmp_path,
                ]
            else:
                raise FileNotFoundError(
                    "Guardiant CLI executable not found ('guardiant' or compiled apps/cli/dist/index.js). "
                    "Ensure 'guardiant' is in PATH or set GUARDIANT_BIN / GUARDIANT_PATH."
                )

        # Build subprocess env: inherit current env. Only overlay Guardiant's
        # own .env if GUARDIANT_ENABLE_AI is set (documented in README.md),
        # allowing deterministic fast static scans without hanging on external LLM calls.
        scan_env = dict(os.environ)
        if os.environ.get("GUARDIANT_ENABLE_AI") == "1":
            dotenv_path = guardiant_dir / ".env"
            if dotenv_path.exists():
                for line in dotenv_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, val = line.partition("=")
                    scan_env.setdefault(key.strip(), val.strip())

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=scan_env,
        )
        stdout, stderr = await proc.communicate()

        # Guardiant CLI returns:
        # 0: no critical/high findings
        # 1: high findings detected
        # 2: critical findings detected
        out_file = Path(tmp_path)
        if not out_file.exists() or out_file.stat().st_size == 0:
            err_msg = stderr.decode(errors="replace").strip()
            raise RuntimeError(
                f"Guardiant scan failed (exit code {proc.returncode}): {err_msg}"
            )

        with open(out_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        raw_findings = data.get("findings", []) if isinstance(data, dict) else data
        return [_map_finding(f, str(repo_path)) for f in raw_findings]

    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

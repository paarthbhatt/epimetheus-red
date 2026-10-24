"""Guardiant security scanner adapter for Epimetheus Red platform.

Headlessly invokes the Guardiant CLI to scan a local repository and maps
its native findings JSON into unified Finding and Evidence models.

Exact CLI command:
    guardiant scan <repo_path> -t directory -f json -o <output_file>
"""
from __future__ import annotations

from app.runtime.sandbox import minimal_env, terminate_process_group
from app.runtime.targets import confine_target, read_source_text
from app.runtime.executor import isolated

import asyncio
import json
import os
import shutil
import sys
import tempfile
import uuid
from dataclasses import replace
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
    from app.runtime.sandbox import DEFAULT_LIMITS, sandbox_kwargs
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity
    from runtime.sandbox import DEFAULT_LIMITS, sandbox_kwargs


# LLM provider API-key env vars the Guardiant CLI auto-detects. By default the
# adapter STRIPS every one of these from the subprocess environment so a scan
# can never silently consume an unrelated key that happens to be exported (the
# GEMINI_API_KEY leak). AI is opt-in and explicit — see _build_scan_env.
_PROVIDER_KEY_ENVS = (
    "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL",
    "GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_API_KEY",
    "NVIDIA_API_KEY", "NVIDIA_BASE_URL", "NVIDIA_MODEL",
    "OPENROUTER_API_KEY", "OPENROUTER_BASE_URL", "OPENROUTER_MODEL",
    "ZENMUX_API_KEY", "ZENMUX_BASE_URL", "ZENMUX_MODEL",
)

# Which concrete env vars each explicit provider maps to. GUARDIANT_AI_API_KEY
# is copied into the key var; GUARDIANT_AI_MODEL into the model var (when the
# provider reads one). This guarantees exactly ONE provider is ever configured.
_PROVIDER_ENV_MAP: dict[str, tuple[str, str | None]] = {
    "anthropic": ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"),
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL"),
    "gemini": ("GEMINI_API_KEY", "GEMINI_MODEL"),
    "nvidia": ("NVIDIA_API_KEY", "NVIDIA_MODEL"),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_MODEL"),
    "zenmux": ("ZENMUX_API_KEY", "ZENMUX_MODEL"),
}


def _build_scan_env(guardiant_dir: Path) -> dict[str, str]:
    """Construct the subprocess environment for the Guardiant CLI.

    Determinism / honesty contract (issue BATCAVE-89, fix #2):
    * The CLI never inherits arbitrary provider keys. Every entry in
      _PROVIDER_KEY_ENVS is removed from the inherited environment.
    * AI is used ONLY when GUARDIANT_ENABLE_AI == "1" AND an explicit provider
      is configured via GUARDIANT_AI_PROVIDER / GUARDIANT_AI_MODEL /
      GUARDIANT_AI_API_KEY. Exactly that one provider's key/model are injected.
    * With AI disabled (the default) the scan is a deterministic static scan.
    """
    env = minimal_env()

    ai_enabled = os.environ.get("GUARDIANT_ENABLE_AI") == "1"
    env["GUARDIANT_ENABLE_AI"] = "1" if ai_enabled else "0"

    if not ai_enabled:
        # Belt-and-suspenders: tell the CLI not to initialise any LLM provider.
        env["GUARDIANT_AI_PROVIDER"] = ""
        return env

    provider = (os.environ.get("GUARDIANT_AI_PROVIDER") or "").strip().lower()
    api_key = os.environ.get("GUARDIANT_AI_API_KEY") or ""
    model = os.environ.get("GUARDIANT_AI_MODEL") or ""
    # Optional OpenAI-compatible base URL override (e.g. a self-hosted proxy).
    # Carried through to the CLI's OPENAI_BASE_URL only for the explicit
    # openai provider — the same key-discipline rule as everywhere else.
    base_url = (os.environ.get("GUARDIANT_AI_BASE_URL") or "").strip()

    if provider not in _PROVIDER_ENV_MAP or not api_key:
        raise RuntimeError(
            "GUARDIANT_ENABLE_AI=1 but no valid explicit provider config. Set "
            "GUARDIANT_AI_PROVIDER (one of: "
            f"{', '.join(sorted(_PROVIDER_ENV_MAP))}) and GUARDIANT_AI_API_KEY."
        )

    key_env, model_env = _PROVIDER_ENV_MAP[provider]
    env[key_env] = api_key
    env["GUARDIANT_AI_PROVIDER"] = provider
    env["GUARDIANT_AI_MODEL"] = model
    if model and model_env:
        env[model_env] = model
    if provider == "openai" and base_url:
        env["OPENAI_BASE_URL"] = base_url
    return env


def _dedupe_findings(findings: list[Finding]) -> list[Finding]:
    """Collapse duplicate findings the CLI can emit for the same issue.

    Key: (engine_finding_id or title, sorted affected locations). The real CLI
    reported each JS vuln twice; this keeps the first occurrence only.
    """
    seen: set[tuple[str, tuple[str, ...]]] = set()
    out: list[Finding] = []
    for f in findings:
        ident = f.engine_finding_id or f.title
        key = (ident, tuple(sorted(f.affected)))
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    return out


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
        evidence_kind="static_analysis",
        status=FindingStatus.OPEN,
    )


@isolated("guardiant", "scan")
async def scan(target: dict[str, Any]) -> list[Finding]:
    """Headlessly scan target with Guardiant and map results to unified findings.

    Args:
        target: Dictionary containing at minimum 'repo_path' (path to local repo).
                Optionally supports 'mock_output' or 'output_file' for testing.

    Returns:
        List of unified Finding models.
    """
    target = confine_target(target)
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
        return _dedupe_findings([_map_finding(f, str(repo_path)) for f in raw_findings])

    if "output_file" in target:
        out_path = Path(target["output_file"])
        if out_path.exists():
            data = json.loads(read_source_text(out_path.parent, out_path))
            raw_findings = data.get("findings", []) if isinstance(data, dict) else data
            return _dedupe_findings([_map_finding(f, str(repo_path)) for f in raw_findings])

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

        scan_env = _build_scan_env(guardiant_dir)

        process_options = sandbox_kwargs(
            replace(
                DEFAULT_LIMITS,
                address_space=3072 * 1024 * 1024,
                open_files=4096,
            ),
            allow_threads=True,
        )
        process_options["env"] = scan_env
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            # Node counts worker threads against RLIMIT_NPROC; retain the
            # memory, CPU, file-size, and descriptor limits without preventing
            # the real CLI from starting its worker pool.
            # Address space: node v26 (V8 heap + JIT + worker pool) aborts with
            # SIGABRT at 1.5GB under ASLR variance; 3GB keeps a real runaway
            # bound while leaving headroom for the CLI's virtual mappings.
            # Open files: the CLI's pnpm dependency tree (ajv et al) opens
            # hundreds of module fds during ESM load; 64 hit EMFILE in CI and
            # silently degraded the CLI to fallback there.
            **process_options,
        )
        try:
            raw_timeout = os.environ.get("ER_GUARDIANT_SCAN_TIMEOUT_SECONDS", "120")
            try:
                scan_timeout = max(5.0, min(300.0, float(raw_timeout)))
            except ValueError:
                scan_timeout = 120.0
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=scan_timeout)
        except asyncio.TimeoutError as exc:
            raise RuntimeError(
                f"Guardiant scan timed out after {scan_timeout:.0f}s; LLM coverage is partial and non-publishable"
            ) from exc
        finally:
            # communicate() can remain open while a descendant keeps a pipe
            # inherited; always tear down the complete process group.
            await terminate_process_group(proc)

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
        findings = _dedupe_findings([_map_finding(f, str(repo_path)) for f in raw_findings])

        # Surface the CLI's honest LLM coverage status (BATCAVE-89 fix #2). When
        # the scan was PARTIAL (LLM requested but unconfigured / rate-limited),
        # annotate every finding so the platform never treats an LLM-degraded
        # scan as a full, completed run.
        llm_status = data.get("llmStatus") if isinstance(data, dict) else None
        if isinstance(llm_status, dict) and llm_status.get("status") == "partial":
            for f in findings:
                f.context["guardiant_llm_status"] = "partial"
                f.context["guardiant_llm_detail"] = llm_status.get("detail", "")
        return findings

    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

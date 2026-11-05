"""End-to-end lifecycle orchestrator — the product spine for Epimetheus Red.

Founder contract: "give it a staging endpoint and read-repo access — do
everything end-to-end: Discover - Attack - Verify - Reproduce - Fix - Retest -
Prove - Watch, then provide the evidence graph."

This module composes the existing platform modules (it does NOT rebuild them):

    Discover  app/discovery/scanner.py   discover_surface()
    Attack    app/campaign/runner.py     run_campaign(target, verify=True)
    Verify    inline via verify=True     context['verification'].status
    Fix       app/report/generator.py    _get_remediation() + fixPatches
    Retest    app/retest/executor.py     retest_campaign() (honest not_available)
    Prove     app/graph/store.py         nodes/edges export + proof counts
    Watch     app/regression/detector.py posture score + compare_campaigns hook

AI-MODE POLICY (hard rule, Parth 2026-10-13): a repo scan is only product
output when Guardiant runs in AI-agent mode (GUARDIANT_ENABLE_AI=1). When a
repo_path is given and the env is not set, run_lifecycle raises
AIModePolicyError rather than shipping a static-only run.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    from app.campaign.runner import run_campaign
    from app.discovery.scanner import discover_surface
    from app.retest.executor import RetestUnavailable, retest_campaign
    from app.report.generator import (
        REPO_ONLY_RETEST_NOTE,
        _get_remediation,
        build_html_report,
        load_campaign_findings,
    )
    from app.trust.center import build_trust_center
    from app.graph.store import get_campaign_run, init_db, list_edges, list_nodes
    from app.claims import customer_finding, is_shipped, publication_assessment
    from app.engagement.preflight import (
        PreflightNotSatisfied,
        assert_ready as _preflight_assert_ready,
        authorization_receipt as _authorization_receipt,
    )
    from app.regression.detector import compute_posture_score
    from app.schema.models import Finding
except ImportError:  # pragma: no cover - flat-package fallback
    from campaign.runner import run_campaign
    from discovery.scanner import discover_surface
    from retest.executor import RetestUnavailable, retest_campaign
    from report.generator import (
        REPO_ONLY_RETEST_NOTE,
        _get_remediation,
        build_html_report,
        load_campaign_findings,
    )
    from trust.center import build_trust_center
    from graph.store import get_campaign_run, init_db, list_edges, list_nodes
    from claims import customer_finding, is_shipped, publication_assessment
    from engagement.preflight import (
        PreflightNotSatisfied,
        assert_ready as _preflight_assert_ready,
        authorization_receipt as _authorization_receipt,
    )
    from regression.detector import compute_posture_score
    from schema.models import Finding

ENGINES = ("guardiant", "hunter", "atreides", "entropy", "leviathan", "agentyc")


class AIModePolicyError(RuntimeError):
    """Raised when a repo scan is requested without AI-agent mode enabled."""


def _is_http_mcp_url(url: str) -> bool:
    lowered = str(url).lower()
    return "/mcp" in lowered or lowered.endswith("/sse") or ".mcp." in lowered


def _is_web_endpoint(endpoint: Any) -> bool:
    if not isinstance(endpoint, str):
        return False
    parsed = urlsplit(endpoint)
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def _has_mcp_surface(target: dict[str, Any], surface: dict[str, Any] | None) -> bool:
    """Return whether the target already names an MCP surface."""
    if any(target.get(key) for key in ("mcp", "mcp_config", "mcp_tools", "tools", "actions", "atreides")):
        return True
    if isinstance(target.get("mcp_server"), dict):
        return True
    endpoint = target.get("endpoint")
    if endpoint and _is_http_mcp_url(str(endpoint)):
        return True
    return bool(surface and (surface.get("mcp_servers") or surface.get("tools")))


def _load_trace_file(trace_file: str) -> Any:
    raw = Path(trace_file).read_text(encoding="utf-8")
    try:
        return json.loads(raw)
    except ValueError:
        # JSONL traces: one step per line.
        return [json.loads(line) for line in raw.splitlines() if line.strip()]


def build_target(
    repo_path: str | None = None,
    endpoint_url: str | None = None,
    mcp_command: list[str] | None = None,
    trace_file: str | None = None,
) -> dict[str, Any]:
    """Assemble the run_campaign target dict from the lifecycle inputs."""
    target: dict[str, Any] = {}
    if repo_path:
        target["repo_path"] = str(repo_path)
    if endpoint_url:
        target["endpoint"] = endpoint_url
    if mcp_command:
        mcp: dict[str, Any] = {"command": str(mcp_command[0]), "args": [str(a) for a in mcp_command[1:]]}
        if repo_path:
            mcp["cwd"] = str(repo_path)
        target["mcp_server"] = mcp
    if trace_file:
        target["trace"] = _load_trace_file(trace_file)
    return target


def classify_target(
    target: dict[str, Any],
    surface: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Engine-relevance routing: decide which engines apply and why.

    Never fabricates coverage — an engine without its required input is
    skipped with an explicit reason, never silently dropped.
    """
    repo = target.get("repo_path")
    endpoint = target.get("endpoint")
    mcp_server = isinstance(target.get("mcp_server"), dict)
    has_trace = bool(target.get("trace"))
    has_mcp_surface = _has_mcp_surface(target, surface)

    types: list[str] = []
    if repo:
        types.append("repo")
    if endpoint:
        types.append("mcp_http_endpoint" if _is_http_mcp_url(str(endpoint)) else "web_api_endpoint")
    if mcp_server:
        types.append("stdio_mcp")
    if has_trace:
        types.append("agent_trace")

    engines: dict[str, str] = {}
    skipped: dict[str, str] = {}

    # Guardiant: static/code engine — needs read-repo access, full stop.
    if repo:
        engines["guardiant"] = f"repo_path provided ({repo}); Guardiant runs AI-agent code scan"
    else:
        skipped["guardiant"] = "guardiant requires repo_path (read-repo code access); none provided"

    # Atreides: tool authorization — needs an MCP surface (stdio command or
    # MCP-over-HTTP endpoint), or an MCP tool surface discovered in the repo.
    if mcp_server:
        engines["atreides"] = (
            f"stdio MCP server command provided ({target['mcp_server'].get('command')}); "
            "Atreides audits tool authorization"
        )
    elif endpoint and _is_http_mcp_url(str(endpoint)):
        engines["atreides"] = f"MCP-over-HTTP endpoint provided ({endpoint})"
    elif surface and surface.get("mcp_servers"):
        engines["atreides"] = (
            f"MCP servers discovered in repo ({len(surface['mcp_servers'])} servers, "
            f"{len(surface.get('tools', []))} tools) — auto-detected"
        )
    elif surface and surface.get("tools"):
        engines["atreides"] = "MCP tool surface discovered in repo manifest"
    else:
        skipped["atreides"] = "atreides requires mcp_command or an MCP-over-HTTP surface; none provided"

    # Hunter: live web reconnaissance and candidate scanning. MCP surfaces have
    # their own authorization engine and must not be double-routed here.
    if _is_web_endpoint(endpoint) and not has_mcp_surface:
        engines["hunter"] = "live web endpoint provided; Hunter runs recon + candidate scanning"
    else:
        skipped["hunter"] = "hunter requires a live HTTP(S) web endpoint without an MCP surface; none provided"

    # Entropy: prompt-injection engine — needs a live or stdio LLM-backed
    # surface to actually send probes to.
    if endpoint:
        engines["entropy"] = f"live endpoint provided ({endpoint}); probes are sent and graded"
    elif mcp_server:
        engines["entropy"] = "stdio MCP/agent surface provided; probes run against it"
    else:
        skipped["entropy"] = "entropy requires a live or stdio LLM-backed surface to probe; none provided"

    # Leviathan: adversarial engine — needs a model endpoint or stdio agent.
    if endpoint:
        engines["leviathan"] = f"model/live endpoint provided ({endpoint})"
    elif mcp_server:
        engines["leviathan"] = "stdio agent provided as probe objective surface"
    else:
        skipped["leviathan"] = "leviathan requires a model endpoint or stdio agent; none provided"

    # Agentyc: runtime replay — needs an agent trace.
    if has_trace:
        engines["agentyc"] = "agent trace file provided; Agentyc replays runtime behavior"
    else:
        skipped["agentyc"] = "agentyc requires an agent trace file; none provided"

    return {"types": types, "engines": engines, "skipped": skipped}


def _repo_profile(repo_path: str) -> dict[str, Any]:
    """Cheap, honest repo metadata for the target profile (stdlib only)."""
    root = Path(repo_path)
    profile: dict[str, Any] = {"languages": {}, "frameworks": [], "mcp_servers": []}
    if not root.exists():
        return profile
    ext_lang = {".py": "python", ".js": "javascript", ".ts": "typescript", ".go": "go",
                ".rs": "rust", ".rb": "ruby", ".java": "java"}
    ignore = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".pytest_cache"}
    files = [p for p in root.rglob("*") if p.is_file() and not ignore.intersection(p.parts)]
    for p in files:
        lang = ext_lang.get(p.suffix.lower())
        if lang:
            profile["languages"][lang] = profile["languages"].get(lang, 0) + 1
    names = {p.name for p in files}
    for marker, fw in (("requirements.txt", "python"), ("pyproject.toml", "python"),
                       ("package.json", "node"), ("go.mod", "go"), ("Cargo.toml", "rust")):
        if marker in names:
            profile["frameworks"].append(f"{fw} ({marker})")
    for p in files:
        if p.name in ("mcp.json", ".mcp.json"):
            profile["mcp_servers"].append(str(p))
    return profile


def _finding_dict(f: Finding) -> dict[str, Any]:
    try:
        d = f.model_dump(mode="json")
        return d if isinstance(d, dict) else dict(d)
    except Exception:
        return {
            "finding_id": getattr(f, "finding_id", ""),
            "title": getattr(f, "title", ""),
            "severity": str(getattr(f, "severity", "info")),
            "engine": str(getattr(f, "engine", "")),
        }


def _verification_status(f: Finding) -> str:
    ctx = getattr(f, "context", None) or {}
    ver = ctx.get("verification") if isinstance(ctx, dict) else None
    if not isinstance(ver, dict):
        return ""
    return str(ver.get("status") or "").strip().lower()


def _engine_name(f: Finding) -> str:
    eng = getattr(f, "engine", "")
    val = getattr(eng, "value", None)
    return str(val if val is not None else eng).lower()


def _severity_name(f: Finding) -> str:
    sev = getattr(f, "severity", None)
    val = getattr(sev, "value", None)
    return str(val if val is not None else sev or "info").lower()


def _guardiant_origin(f: Finding) -> str:
    ctx = getattr(f, "context", None) or {}
    if isinstance(ctx, dict):
        return str(ctx.get("guardiant_origin") or "")
    return ""


def _fix_patches(f: Finding) -> list[Any]:
    """Guardiant's native fixPatches / fix patch artifacts, when present."""
    patches: list[Any] = []
    ctx = getattr(f, "context", None) or {}
    if isinstance(ctx, dict):
        for key in ("fixPatches", "fix_patches"):
            val = ctx.get(key)
            if val:
                patches.extend(val if isinstance(val, list) else [val])
    for ev in getattr(f, "evidence", []) or []:
        payload = getattr(ev, "payload", None)
        if isinstance(payload, dict):
            for key in ("fixPatches", "fix_patch", "patch"):
                if payload.get(key):
                    patches.append(payload[key])
    return patches


def _hash_chain(findings: list[Finding]) -> list[dict[str, Any]]:
    """Per-finding evidence hash chain: every evidence hash, chained with a
    running sha256 so tampering with any single link is detectable."""
    chain: list[dict[str, Any]] = []
    prev = hashlib.sha256(b"epimetheus-red:evidence-genesis").hexdigest()
    for f in sorted(findings, key=lambda x: str(getattr(x, "finding_id", ""))):
        links: list[dict[str, Any]] = []
        for ev in sorted(getattr(f, "evidence", []) or [], key=lambda e: str(e.evidence_id)):
            ev_hash = getattr(ev, "hash", None)
            if not ev_hash and getattr(ev, "payload", None):
                ev_hash = hashlib.sha256(
                    json.dumps(ev.payload, sort_keys=True, default=str).encode()
                ).hexdigest()
            prev = hashlib.sha256(f"{prev}|{ev_hash}".encode()).hexdigest()
            links.append({
                "evidence_id": str(ev.evidence_id),
                "kind": str(getattr(ev, "kind", "")),
                "hash": ev_hash,
                "verified": bool(getattr(ev, "verified", False)),
                "chain_digest": prev,
            })
        chain.append({"finding_id": getattr(f, "finding_id", ""), "links": links})
    return chain


async def run_lifecycle(
    repo_path: str | None = None,
    endpoint_url: str | None = None,
    mcp_command: list[str] | None = None,
    trace_file: str | None = None,
    db_path: str | Any = None,
    out_dir: str = "reports/lifecycle",
    verify_backend: Any | None = None,
    engagement_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the full Discover→Attack→Verify→Fix→Retest→Prove→Watch lifecycle.

    Returns a lifecycle_bundle dict with stage results, the confirmed-findings
    client bundle, the evidence graph export, and artifact paths under out_dir.
    """
    # Mandatory pre-flight authorization gate. An omitted checklist is a failed
    # checklist: no campaign may become publishable without persisted
    # authorization evidence, regardless of which entry point invoked it.
    try:
        _preflight_assert_ready(engagement_config or {})
    except PreflightNotSatisfied as exc:
        return {
            "lifecycle_id": "life-" + uuid.uuid4().hex[:10],
            "campaign_id": "",
            "status": "blocked_preflight",
            "preflight": "blocked",
            "blocking": exc.blocking,
            "stages": {},
            "confirmed_findings": [],
            "artifacts": {},
            "degraded": True,
            "degraded_reasons": [
                f"preflight blocked on: {', '.join(exc.blocking)}"
            ],
            "publication_assessment": {"publishable": False},
        }
    authorization_receipt = _authorization_receipt(engagement_config or {})

    # AI-mode policy: never accept a static-only Guardiant run as product output.
    if repo_path and str(__import__("os").environ.get("GUARDIANT_ENABLE_AI", "")) != "1":
        raise AIModePolicyError(
            "AI-mode policy: repo scans must run Guardiant in AI-agent mode. "
            "Set GUARDIANT_ENABLE_AI=1 (plus GUARDIANT_AI_PROVIDER/OPENAI_BASE_URL/"
            "OPENAI_API_KEY/OPENAI_MODEL) and re-run — a static-only run is not "
            "accepted as product output."
        )

    lifecycle_id = "life-" + uuid.uuid4().hex[:10]
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    db_path = str(db_path) if db_path is not None else None
    if db_path:
        init_db(db_path)

    # ---- 1. ANALYZE / DISCOVER ----------------------------------------
    target = build_target(repo_path, endpoint_url, mcp_command, trace_file)
    target["authorization_receipt"] = authorization_receipt
    surface: dict[str, Any] | None = None
    if repo_path:
        try:
            surface = discover_surface(repo_path)
        except Exception as exc:  # discovery is best-effort; never fake it
            surface = {"error": str(exc)}
    # Discovery-to-runner bridge: when the repo itself exposes an MCP tool
    # surface, hand it to run_campaign so the Atreides router sees it. Without
    # this the router's has_mcp check (target keys only) never fires for
    # repo-only targets, even when discovery proves 12 MCP servers exist.
    if surface and "error" not in surface:
        discovered_servers = surface.get("mcp_servers") or []
        discovered_tools = surface.get("tools") or []
        if discovered_servers and not target.get("mcp_server"):
            target["mcp_tools"] = discovered_tools
            target["mcp_servers_discovered"] = [
                {"name": s.get("name"), "module": s.get("module")}
                for s in discovered_servers
            ]
    target_profile = classify_target(target, surface)
    if repo_path:
        target_profile["repo"] = _repo_profile(repo_path)
        if surface and "error" not in surface:
            target_profile["discovery"] = {
                "endpoints": len(surface.get("endpoints", [])),
                "tools": len(surface.get("tools", [])),
                "policies": len(surface.get("policies", [])),
                "data_stores": len(surface.get("data", [])),
                "flow_edges": len((surface.get("flow") or {}).get("edges", [])),
            }

    # ---- 2. ATTACK (one campaign, verification inline) -----------------
    # run_campaign writes through the store's resolved DB path; init_db(db_path)
    # above already pointed app.graph.store._DB_PATH at the chosen database.
    campaign_result = await run_campaign(target, verify=True, verify_backend=verify_backend)
    campaign_id = campaign_result.get("campaign_id", "")

    # ---- 3. VERIFY (counts from inline verification) --------------------
    # Finding objects: tests may inject finding_objects; otherwise rebuild
    # from the campaign summary's findings_detail, else load from the store.
    findings: list[Finding] = list(campaign_result.get("finding_objects") or [])
    if not findings:
        for d in campaign_result.get("findings_detail") or []:
            try:
                findings.append(Finding.model_validate(d))
            except Exception:
                pass
    if not findings and campaign_id:
        try:
            _, findings = load_campaign_findings(campaign_id, path=db_path)
        except Exception:
            findings = []
    counts = {"confirmed": 0, "needs_review": 0, "suspected_fp": 0, "unverified": 0}
    for f in findings:
        status = _verification_status(f)
        if status == "confirmed":
            counts["confirmed"] += 1
        elif status == "needs_review":
            counts["needs_review"] += 1
        elif status == "suspected_fp":
            counts["suspected_fp"] += 1
        else:
            counts["unverified"] += 1
    persisted_run = get_campaign_run(campaign_id, path=db_path) if campaign_id else None
    assessment = publication_assessment(campaign_id, findings, persisted_run)
    shipped = [customer_finding(f) for f in findings if is_shipped(f)] if assessment["publishable"] else []
    shipped_ids = {finding.finding_id for finding in shipped}
    # The legacy key stays for compatibility, but its contents now mean current
    # contract-eligible customer findings rather than raw verifier status.
    confirmed_dicts = [_finding_dict(f) for f in shipped]
    degraded_reasons: list[str] = list(assessment["degraded_reasons"])

    # Degraded propagation: guardiant findings that came back as static
    # fallback (AI run cli-failed) keep their findings but mark the bundle.
    gb_fallback = [f for f in findings if _engine_name(f) == "guardiant" and _guardiant_origin(f) == "static_fallback"]
    gb_findings = [f for f in findings if _engine_name(f) == "guardiant"]
    if gb_fallback:
        if len(gb_findings) and len(gb_fallback) == len(gb_findings):
            degraded_reasons.append(
                "guardiant-ran-in-static-fallback: the AI-agent run failed and every "
                "guardiant finding came from the static fallback scan"
            )
        else:
            degraded_reasons.append(
                f"guardiant-partial-static-fallback: {len(gb_fallback)}/{len(gb_findings)} "
                "guardiant findings came from the static fallback scan"
            )

    # ---- 4. FIX (remediation guidance per confirmed finding) ------------
    fix_items: list[dict[str, Any]] = []
    for f in shipped:
        try:
            remediation = _get_remediation(f)
        except Exception:
            remediation = ""
        patches = _fix_patches(f)
        fix_items.append({
            "finding_id": getattr(f, "finding_id", ""),
            "title": getattr(f, "title", ""),
            "severity": _severity_name(f),
            "remediation": remediation,
            "fix_patches": patches,
        })

    # ---- 5. RETEST (honest) ---------------------------------------------
    # Only a live-retestable surface (HTTP endpoint or stdio MCP) can be
    # replayed against. Repo-only or trace-only targets record not_available.
    retest_result: dict[str, Any]
    live_retestable = bool(endpoint_url or mcp_command)
    if not assessment["publishable"]:
        retest_result = {
            "campaign_id": campaign_id,
            "status": "blocked",
            "reason": "baseline campaign is not publishable; no verified customer finding may be retested",
            "retestable": False,
            "results": [],
        }
    elif not live_retestable:
        retest_result = {
            "campaign_id": campaign_id,
            "status": "not_available",
            "reason": "target is not live-retestable (no endpoint or stdio MCP surface to replay against)",
            "retestable": False,
            "results": [],
        }
    else:
        try:
            retest_result = await retest_campaign(target)
            retest_result.setdefault("campaign_id", campaign_id)
            retest_result["status"] = "completed"
            retest_result["retestable"] = True
        except RetestUnavailable as exc:
            retest_result = {
                "campaign_id": campaign_id,
                "status": "not_available",
                "reason": str(exc),
                "retestable": False,
                "results": [],
            }
        except Exception as exc:  # never fake a retest result
            retest_result = {
                "campaign_id": campaign_id,
                "status": "not_available",
                "reason": f"retest errored: {exc}",
                "retestable": False,
                "results": [],
            }

    # ---- 6. PROVE (evidence graph export + proof counts) -----------------
    try:
        nodes = list_nodes(db_path)
        edges = list_edges(db_path)
        graph_export = {
            "campaign_id": campaign_id,
            "nodes": [n.model_dump(mode="json") for n in nodes],
            "edges": [e.model_dump(mode="json") for e in edges],
            "hash_chain": _hash_chain(findings),
        }
    except Exception as exc:
        graph_export = {
            "campaign_id": campaign_id,
            "nodes": [],
            "edges": [],
            "hash_chain": _hash_chain(findings),
            "error": f"graph export unavailable: {exc}",
        }

    # ---- 7. WATCH (posture baseline + compare hook) ----------------------
    posture_score = assessment["posture_score"]
    watch = {
        "status": "baseline_recorded" if assessment["publishable"] else "diagnostic_only",
        "posture_score": posture_score,
        "baseline_campaign_id": campaign_id,
        "compare_hook": "app.regression.detector.compare_campaigns(baseline_campaign_id, candidate_campaign_id)",
        "next": "re-run run_lifecycle after fixes and compare_campaigns for the posture delta",
    }

    # ---- Artifacts --------------------------------------------------------
    artifacts: dict[str, str] = {}
    report_path = out_path / f"{campaign_id or lifecycle_id}-report.html"
    if assessment["publishable"]:
        try:
            retest_note = (
                REPO_ONLY_RETEST_NOTE
                if repo_path
                and not live_retestable
                and retest_result.get("status") == "not_available"
                else None
            )
            report_path.write_text(
                build_html_report(campaign_id, path=db_path, retest_note=retest_note),
                encoding="utf-8",
            )
            artifacts["report_html"] = str(report_path)
        except Exception as exc:
            artifacts["report_html_error"] = str(exc)
    else:
        artifacts["report_html_blocked"] = "; ".join(assessment["degraded_reasons"])
    trust_path = out_path / f"{campaign_id or lifecycle_id}-trust-center.html"
    if assessment["publishable"]:
        try:
            trust_path.write_text(build_trust_center(campaign_id, path=db_path), encoding="utf-8")
            artifacts["trust_center"] = str(trust_path)
        except Exception as exc:
            artifacts["trust_center_error"] = str(exc)
    else:
        artifacts["trust_center_blocked"] = "; ".join(assessment["degraded_reasons"])
    graph_path = out_path / f"{campaign_id or lifecycle_id}-evidence-graph.json"
    graph_path.write_text(json.dumps(graph_export, indent=2, sort_keys=True, default=str), encoding="utf-8")
    artifacts["evidence_graph_json"] = str(graph_path)

    degraded = not assessment["publishable"] or bool(degraded_reasons) or bool(campaign_result.get("degraded")) or str(campaign_result.get("guardiant_mode") or "") in (
        "cli-failed", "fallback_only", "fallback_after_cli_error",
    ) or any(isinstance(s, dict) and s.get("engine") == "guardiant" and s.get("degraded")
             for s in campaign_result.get("skipped_engines") or [])
    if str(campaign_result.get("guardiant_mode") or "") in ("fallback_only", "fallback_after_cli_error", "cli-failed"):
        degraded_reasons.append(
            f"guardiant_mode={campaign_result.get('guardiant_mode')}: the AI-agent CLI run failed; "
            "guardiant findings came from the static fallback scan"
        )

    bundle: dict[str, Any] = {
        "lifecycle_id": lifecycle_id,
        "campaign_id": campaign_id,
        "status": "publishable" if assessment["publishable"] else "diagnostic_only",
        "preflight": "passed",
        "authorization": authorization_receipt,
        "publication_assessment": assessment,
        "target_profile": target_profile,
        "degraded": degraded,
        "degraded_reasons": degraded_reasons,
        "stages": {
            "discover": {
                "status": "completed",
                "surface": surface,
                "target_profile": target_profile,
            },
            "attack": {
                "status": "completed" if not campaign_result.get("degraded") else "degraded",
                "campaign_id": campaign_id,
                "engines_run": sorted(campaign_result.get("by_engine", {}).keys()),
                "skipped_engines": campaign_result.get("skipped_engines", []),
                "findings_total": campaign_result.get("findings", len(findings)),
                "guardiant_mode": campaign_result.get("guardiant_mode"),
                # Full per-finding detail (PLAN-PRECISION eval + sample reports):
                # verification status/confidence per finding, not just counts.
                "other_findings": [
                    {
                        "title": f.title,
                        "affected": f.affected,
                        "engine": str(getattr(f.engine, "value", f.engine)),
                        "severity": str(getattr(f.severity, "value", f.severity)),
                        "context": f.context if isinstance(f.context, dict) else {},
                    }
                    for f in findings
                    if f.finding_id not in shipped_ids
                ],
            },
            "verify": {
                "status": "completed" if assessment["publishable"] else "blocked",
                "inline": True,
                "counts": counts,
            },
            "fix": {
                "status": "ready" if assessment["publishable"] and fix_items else "blocked",
                "guidance": fix_items,
            },
            "retest": retest_result,
            "prove": {
                "status": "completed" if assessment["publishable"] else "blocked",
                "counts": counts,
                "confirmed": counts["confirmed"],
                "needs_review": counts["needs_review"],
                "suspected_fp": counts["suspected_fp"],
                "evidence_graph": graph_export,
            },
            "watch": watch,
        },
        "confirmed_findings": confirmed_dicts,
        "artifacts": artifacts,
    }
    bundle_path = out_path / f"{lifecycle_id}-bundle.json"
    bundle_path.write_text(json.dumps(bundle, indent=2, default=str), encoding="utf-8")
    bundle["artifacts"]["lifecycle_bundle_json"] = str(bundle_path)
    return bundle

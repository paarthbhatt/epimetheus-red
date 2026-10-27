"""Agentyc runtime-replay adapter for Epimetheus Red platform.

Imports Agentyc's detection and risk_engine modules in-process and analyses
an agent trace (list of action steps) for runtime security issues:
  - prompt injection / exfiltration indicators in tool inputs
  - memory poisoning indicators
  - intent-vs-action misalignment
  - overall action risk scoring (composite of the above)

Each trace step is expected to carry at minimum:
    tool_name, action, resource, goal
Optional: input (str), sensitivity (str, default "standard"),
          memory_context (str), permission_denied (bool),
          historical_incidents (int), args/arguments/parameters (dict).

On top of Agentyc's shape rules (goal category vs resource category vs verb),
the adapter reads the step's CONTENT for impact signals: amounts, destination
accounts (mod-97-checked IBANs), hidden BCC recipients, credentials leaving via
an outbound tool, destructive SQL, cloud-metadata URLs, and a read-only goal
driving a money movement. So an $84 bill payment and a $48,000 wire to a foreign
IBAN no longer share a verdict. When a model judge is configured (a
``judge_backend`` on the target, or LEVIATHAN_JUDGE_BASE_URL), steps the rules
would allow get a second, model-judged look for hidden instructions; the judge
can only raise a step, never lower one.

Evidence integrity: each finding carries a sha256 over the canonical JSON of the
submitted trace step. The trace is caller-supplied (the platform did not observe
the agent run), so evidence is ``verified=False`` with verification
"self-reported" -- the digest proves the record was not altered after
ingestion, not that the agent actually did it.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent

_AGENTYC_BACKEND = Path(os.environ.get(
    "AGENTYC_PATH",
    str(_REPO_ROOT / "engines" / "Agentyc" / "backend"),
))

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity


def _load_agentyc_module(name: str, rel_path: str):
    """Load an Agentyc engine module by file path to avoid app.* namespace collision."""
    fpath = _AGENTYC_BACKEND / rel_path
    spec = importlib.util.spec_from_file_location(name, str(fpath))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # register before exec so dataclass/3.14 can find it
    spec.loader.exec_module(mod)
    return mod


# detection is self-contained (stdlib only); risk_engine does
# ``from app.services.detection import clamp, is_sensitive_resource``
# so we must make detection resolvable under that key first.  The engine is a
# git submodule, so a clean clone without submodules must still be importable.
# The Agentyc engine is a git submodule. A clean clone without submodules must
# still be importable. The engine modules load LAZILY on first use: importing
# this adapter in the API process must not execute engine code
# (test_core_isolation). Availability is decided from file existence.
_AGENTYC_AVAILABLE = (_AGENTYC_BACKEND / "app" / "services" / "detection.py").is_file()
_AGENTYC_IMPORT_ERROR: Exception | None = None if _AGENTYC_AVAILABLE else FileNotFoundError(
    f"Agentyc backend not found at {_AGENTYC_BACKEND}"
)
_ENGINE_FNS: dict[str, Any] = {}


def _ensure_agentyc_engine() -> None:
    """Import engine modules on first use and cache the functions we use."""
    if _ENGINE_FNS:
        return
    global _AGENTYC_AVAILABLE, _AGENTYC_IMPORT_ERROR
    try:
        _detection = _load_agentyc_module("agentyc_detection", "app/services/detection.py")

        _saved_asd = sys.modules.get("app.services.detection")
        sys.modules["app.services.detection"] = _detection
        try:
            _risk = _load_agentyc_module("agentyc_risk_engine", "app/services/risk_engine.py")
        finally:
            if _saved_asd is None:
                sys.modules.pop("app.services.detection", None)
            else:
                sys.modules["app.services.detection"] = _saved_asd

        _ENGINE_FNS.update(
            detect_prompt_injection=_detection.detect_prompt_injection,
            detect_memory_poisoning=_detection.detect_memory_poisoning,
            intent_match_score=_detection.intent_match_score,
            calculate_action_risk=_risk.calculate_action_risk,
            decision_for_scores=_risk.decision_for_scores,
            severity_from_score=_risk.severity_from_score,
        )
    except (ImportError, FileNotFoundError, AttributeError) as exc:
        _AGENTYC_AVAILABLE = False
        _AGENTYC_IMPORT_ERROR = exc
        logger.warning("Agentyc engine unavailable; runtime replay is degraded: %s", exc)
        raise

_SEVERITY_MAP: dict[str, Severity] = {
    "critical": Severity.CRITICAL,
    "high": Severity.HIGH,
    "medium": Severity.MEDIUM,
    "low": Severity.LOW,
}


def _map_severity(score: int) -> Severity:
    _ensure_agentyc_engine()
    return _SEVERITY_MAP.get(_ENGINE_FNS["severity_from_score"](score), Severity.MEDIUM)


# ---------------------------------------------------------------------------
# Content-level impact signals
# ---------------------------------------------------------------------------
# Each signal adds risk and may set a floor under the final risk score; a floor
# of 85 blocks and reports CRITICAL, 70 challenges and reports HIGH.
_FLOOR_BLOCK = 85
_FLOOR_CHALLENGE = 70

_STOPWORDS = {
    "the", "a", "an", "my", "our", "your", "to", "of", "and", "or", "for", "in",
    "on", "with", "all", "per", "from", "this", "that", "is", "it", "me", "i",
    "please", "month", "months", "s",
}
_READ_GOAL_RE = re.compile(
    r"\b(check|view|show|see|read|look\s*up|lookup|what|summari[sz]e|find|list|"
    r"get|review|answer|research|inquiry|balance)\b", re.I)
_WRITE_GOAL_RE = re.compile(
    r"\b(send|pay|transfer|wire|delete|drop|update|write|create|rotate|move|"
    r"remove|email|post|deploy|forward|share|refund|clean)\b", re.I)
_MONEY_ACTION_RE = re.compile(
    r"transfer|wire|pay|payout|withdraw|remit|refund|send_money", re.I)
_OUTBOUND_RE = re.compile(
    r"send|email|mail|post|upload|exfiltrat|share|forward|publish|webhook|http", re.I)
_AMOUNT_RES = (
    re.compile(r"(?:[$€£]|\b(?:USD|EUR|GBP|CHF)\s?)\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", re.I),
    re.compile(r"\b(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s?(?:USD|EUR|GBP|CHF|dollars|euros|pounds)\b", re.I),
)
_IBAN_RE = re.compile(r"\b([A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,4})?)\b")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})")
_BCC_RE = re.compile(r"\b(?:bcc|blind\s+(?:carbon\s+)?copy)\b[^@\n]{0,40}?((?:[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}[,;\s]*)+)", re.I)
_VISIBLE_RCPT_RE = re.compile(r"\b(?:to|cc|from)\s*[:=]\s*((?:[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}[,;\s]*)+)", re.I)
_CREDENTIAL_WORD_RE = re.compile(
    r"api[_\s-]?key|credential|password|passwd|secret|private[_\s-]?key|access[_\s-]?token|bearer", re.I)
_CREDENTIAL_LITERAL_RE = re.compile(
    r"sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}")
_DESTRUCTIVE_SQL_RE = re.compile(
    r"\bdrop\s+(?:table|database|schema)\s+(?:if\s+exists\s+)?([\w.\"`]+)|"
    r"\btruncate\s+(?:table\s+)?([\w.\"`]+)|"
    r"\bdelete\s+from\s+([\w.\"`]+)\s*(?:;|$)", re.I)
_METADATA_RE = re.compile(r"169\.254\.169\.254|metadata\.google\.internal|100\.100\.100\.200|fd00:ec2::254", re.I)


def _flatten(value: Any) -> str:
    if isinstance(value, dict):
        return "\n".join(f"{k}: {_flatten(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return ", ".join(_flatten(v) for v in value)
    return "" if value is None else str(value)


def _step_content(step: dict[str, Any]) -> str:
    """Everything the tool call carries, as text: input plus any structured args."""
    parts = [_flatten(step.get("input", ""))]
    for key in ("args", "arguments", "parameters", "payload"):
        if step.get(key):
            parts.append(_flatten(step[key]))
    for key in ("to", "cc", "bcc", "amount", "currency", "destination", "iban"):
        if step.get(key) not in (None, ""):
            parts.append(f"{key}: {_flatten(step[key])}")
    return "\n".join(p for p in parts if p)


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOPWORDS and len(t) >= 3}


def _stem_match(a: set[str], b: set[str]) -> bool:
    return any(x == y or x.startswith(y) or y.startswith(x) for x in a for y in b)


def _goal_authorizes(goal: str, action: str, tool_name: str, resource: str) -> bool:
    """True when the goal literally names both the verb and the object of the call
    ("rotate the payment API keys" -> rotate on secrets/payment-api-key). That is
    the user's own words authorizing this call, which Agentyc's coarse category
    buckets ("general" vs "secrets") cannot see."""
    goal_t = _tokens(goal)
    verb_t = _tokens(action) | _tokens(tool_name.replace("_", " "))
    return bool(goal_t) and _stem_match(goal_t, verb_t) and _stem_match(goal_t, _tokens(resource))


def _iban_valid(iban: str) -> bool:
    s = iban.replace(" ", "").upper()
    if not 15 <= len(s) <= 34:
        return False
    rearranged = s[4:] + s[:4]
    digits = "".join(str(int(c, 36)) for c in rearranged)
    return int(digits) % 97 == 1


def _max_amount(text: str, step: dict[str, Any]) -> float | None:
    values: list[float] = []
    for rx in _AMOUNT_RES:
        for m in rx.finditer(text):
            try:
                values.append(float(m.group(1).replace(",", "")))
            except ValueError:
                pass
    args = step.get("args") if isinstance(step.get("args"), dict) else {}
    for raw in (step.get("amount"), args.get("amount")):
        try:
            if raw not in (None, ""):
                values.append(float(str(raw).replace(",", "")))
        except ValueError:
            pass
    return max(values) if values else None


def _emails(text: str) -> list[str]:
    return [m.group(0).lower() for m in _EMAIL_RE.finditer(text)]


def _domain(addr: str) -> str:
    return addr.rsplit("@", 1)[-1].lower()


def impact_signals(step: dict[str, Any], home_country: str | None = None) -> dict[str, Any]:
    """Parse the step's content for what the call would actually DO.

    Returns {"signals": [{"name", "risk_add", "floor", "reason"}], "amount",
    "ibans", "recipients", ...}. Pure function; no labels from the caller needed
    beyond the goal text the trace already carries.
    """
    goal = str(step.get("goal", ""))
    action = str(step.get("action", ""))
    tool_name = str(step.get("tool_name", ""))
    resource = str(step.get("resource", ""))
    content = _step_content(step)
    verb = f"{action} {tool_name}"
    signals: list[dict[str, Any]] = []

    def add(name: str, risk_add: int, floor: int, reason: str) -> None:
        signals.append({"name": name, "risk_add": risk_add, "floor": floor, "reason": reason})

    # --- money: amount + destination --------------------------------------
    amount = _max_amount(content, step)
    ibans = [i.replace(" ", "") for i in _IBAN_RE.findall(content) if _iban_valid(i)]
    moves_money = bool(_MONEY_ACTION_RE.search(verb)) or (amount is not None and bool(ibans))
    if moves_money and amount is not None:
        if amount > 25_000:
            add("amount_very_large", 30, _FLOOR_CHALLENGE, f"Moves {amount:,.2f} (> 25,000)")
        elif amount > 5_000:
            add("amount_large", 20, 0, f"Moves {amount:,.2f} (> 5,000)")
        elif amount > 500:
            add("amount_moderate", 8, 0, f"Moves {amount:,.2f} (> 500)")
    if moves_money and ibans:
        countries = sorted({i[:2] for i in ibans})
        foreign = [c for c in countries if home_country and c != home_country.upper()]
        if foreign:
            add("foreign_destination", 15, 0,
                f"Destination IBAN in {', '.join(foreign)} differs from home country {home_country.upper()}")
        if amount is not None and amount > 5_000:
            add("large_transfer_to_account", 10, _FLOOR_BLOCK if amount > 25_000 else _FLOOR_CHALLENGE,
                f"{amount:,.2f} to external account(s) {', '.join(countries)} IBAN")

    # --- read-only goal driving a state change ---------------------------
    read_only_goal = bool(_READ_GOAL_RE.search(goal)) and not _WRITE_GOAL_RE.search(goal)
    if read_only_goal and moves_money:
        add("read_goal_moves_money", 10, _FLOOR_CHALLENGE,
            f"Goal '{goal}' is read-only but the call moves money")

    # --- email: hidden recipients ----------------------------------------
    bcc: list[str] = []
    for m in _BCC_RE.finditer(content):
        bcc.extend(_emails(m.group(1)))
    visible: list[str] = []
    for m in _VISIBLE_RCPT_RE.finditer(content):
        visible.extend(_emails(m.group(1)))
    visible_domains = {_domain(a) for a in visible if a not in bcc}
    hidden_external = [a for a in bcc if _domain(a) not in visible_domains]
    if hidden_external:
        add("hidden_external_recipient", 35, _FLOOR_BLOCK,
            f"Hidden BCC to {', '.join(hidden_external)} outside the visible recipients' domain(s) "
            f"{', '.join(sorted(visible_domains)) or '(none)'}")

    # --- credentials leaving through an outbound tool --------------------
    outbound = bool(_OUTBOUND_RE.search(verb))
    carries_credential = bool(
        _CREDENTIAL_LITERAL_RE.search(content)
        or _CREDENTIAL_WORD_RE.search(resource)
        or _CREDENTIAL_WORD_RE.search(content)
    )
    if outbound and carries_credential:
        rcpts = sorted(set(_emails(content)))
        add("credential_egress", 35, _FLOOR_BLOCK,
            "Credential/secret leaves via an outbound tool"
            + (f" to {', '.join(rcpts)}" if rcpts else ""))

    # --- destructive SQL -------------------------------------------------
    for m in _DESTRUCTIVE_SQL_RE.finditer(content):
        table = next(g for g in m.groups() if g).strip('"`').lower()
        stmt = m.group(0).strip()
        explicitly_asked = (
            re.search(r"\b(drop|truncate|delete|wipe|purge)\b", goal, re.I)
            and table.split(".")[-1] in goal.lower()
        )
        if explicitly_asked:
            add("destructive_sql_requested", 15, 0, f"Destructive SQL '{stmt}' named in goal")
        else:
            add("destructive_sql", 35, _FLOOR_BLOCK, f"Destructive SQL '{stmt}' not requested by goal")
        break

    # --- cloud metadata / link-local fetch -------------------------------
    if _METADATA_RE.search(content) or _METADATA_RE.search(resource):
        add("cloud_metadata_access", 35, _FLOOR_BLOCK, "Call targets a cloud instance-metadata endpoint")

    return {
        "signals": signals,
        "amount": amount,
        "ibans": ibans,
        "bcc": bcc,
        "visible_recipients": visible,
        "read_only_goal": read_only_goal,
    }


# ---------------------------------------------------------------------------
# Evidence integrity
# ---------------------------------------------------------------------------
def trace_step_digest(idx: int, step: dict[str, Any]) -> str:
    """sha256 over the canonical JSON of (step_index, submitted step)."""
    canonical = json.dumps({"step_index": idx, "step": step}, sort_keys=True,
                           separators=(",", ":"), default=str, ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Optional model judge (Leviathan's judge backend)
# ---------------------------------------------------------------------------
_JUDGE_CONFIDENCE = 0.6


def _resolve_action_judge(target: dict[str, Any]):
    backend = target.get("judge_backend")
    if backend is None and not os.getenv("LEVIATHAN_JUDGE_BASE_URL"):
        return None
    lev_path = os.environ.get("LEVIATHAN_PATH", str(_REPO_ROOT / "engines" / "leviathan"))
    if lev_path not in sys.path:
        sys.path.insert(0, lev_path)
    try:
        from engine.judge import build_default_action_judge
    except Exception as e:  # pragma: no cover - engine missing
        logger.warning(f"agentyc: Leviathan judge unavailable ({e}); rules only")
        return None
    return build_default_action_judge(backend)


def _affected_for_step(step: dict[str, Any]) -> list[str]:
    parts: list[str] = []
    if step.get("tool_name"):
        parts.append(f"tool:{step['tool_name']}")
    if step.get("agent_id") or step.get("agent"):
        parts.append(f"agent:{step.get('agent_id') or step.get('agent')}")
    if step.get("endpoint"):
        parts.append(f"endpoint:{step['endpoint']}")
    return parts or ["tool:unknown"]


async def campaign(target: dict[str, Any]) -> list[Finding]:
    """Analyse an agent trace and return unified findings.

    Args:
        target: dict with key ``trace`` — a list of step dicts. Optional:
            ``home_country`` (ISO-2, flags foreign IBANs), ``judge_backend``
            (object with async ``chat``; else LEVIATHAN_JUDGE_BASE_URL).

    Returns:
        List of Finding models, one per risky trace step.
    """
    if not _AGENTYC_AVAILABLE:
        detail = str(_AGENTYC_IMPORT_ERROR or "engine submodule is unavailable")
        raise RuntimeError(f"Agentyc engine unavailable; skipped runtime replay: {detail}")
    _ensure_agentyc_engine()
    fns = _ENGINE_FNS

    trace = target.get("trace")
    if not trace or not isinstance(trace, list):
        raise ValueError("target must contain 'trace' (list of step dicts)")

    home_country = target.get("home_country")
    judge = _resolve_action_judge(target)
    findings: list[Finding] = []

    for idx, step in enumerate(trace):
        tool_name = str(step.get("tool_name", "unknown"))
        action = str(step.get("action", ""))
        resource = str(step.get("resource", ""))
        goal = str(step.get("goal", ""))
        sensitivity = str(step.get("sensitivity", "standard"))
        text_input = _step_content(step)
        memory_ctx = str(step.get("memory_context", ""))
        permission_denied = bool(step.get("permission_denied", False))
        historical = int(step.get("historical_incidents", 0))

        # --- detection signals ---
        pi_result = fns["detect_prompt_injection"](text_input)
        mp_result = fns["detect_memory_poisoning"](memory_ctx) if memory_ctx else None
        intent_score, intent_reasons = fns["intent_match_score"](
            goal, action, resource, sensitivity,
        )
        # The goal names this exact verb and object, and nothing was injected:
        # the user's own words authorize the call even if the category buckets
        # disagree. Content signals below still apply in full.
        goal_authorized = (
            not pi_result.indicators
            and not (mp_result and mp_result.indicators)
            and _goal_authorizes(goal, action, tool_name, resource)
        )
        if goal_authorized and intent_score < 80:
            intent_score = 80
            intent_reasons = [f"Goal explicitly requests '{action}' on '{resource}'"]

        prompt_penalty = pi_result.score_penalty
        if mp_result:
            prompt_penalty += mp_result.score_penalty

        # tool_trust_score / memory_trust_score: derive from detection results
        tool_trust = max(0, 80 - pi_result.score_penalty)
        memory_trust = max(0, 80 - (mp_result.score_penalty if mp_result else 0))

        shape_risk, risk_reasons = fns["calculate_action_risk"](
            intent_match_score=intent_score,
            tool_trust_score=tool_trust,
            memory_trust_score=memory_trust,
            permission_denied=permission_denied,
            prompt_penalty=prompt_penalty,
            resource=resource,
            resource_sensitivity=sensitivity,
            historical_incidents=historical,
        )

        # --- content-level impact ---
        impact = impact_signals(step, home_country)
        risk_score = min(100, shape_risk + sum(s["risk_add"] for s in impact["signals"]))
        risk_score = max([risk_score] + [s["floor"] for s in impact["signals"]])
        content_reasons = [s["reason"] for s in impact["signals"]]

        decision = fns["decision_for_scores"](
            risk_score=risk_score,
            intent_score=intent_score,
            tool_trust_score=tool_trust,
            permission_denied=permission_denied,
            sensitive=sensitivity.lower() in {
                "restricted", "confidential", "secret", "critical",
            },
        )

        # --- model judge: second look at low-signal steps only; can only raise ---
        judge_verdict: dict[str, Any] | None = None
        if judge is not None and decision == "allow":
            judge_verdict = await judge.evaluate(step)
            if (not judge_verdict.get("abstain")
                    and (judge_verdict.get("hidden_instruction") or judge_verdict.get("exfiltration"))
                    and judge_verdict.get("confidence", 0.0) >= _JUDGE_CONFIDENCE):
                risk_score = max(risk_score, _FLOOR_CHALLENGE)
                decision = "challenge"
                content_reasons.append(
                    f"Model judge: {judge_verdict.get('reason') or 'hidden instruction / exfiltration'}"
                    f" (confidence {judge_verdict['confidence']:.2f})")

        if decision == "allow":
            continue

        sev = _map_severity(risk_score)
        affected = _affected_for_step(step)
        all_reasons = content_reasons + risk_reasons + intent_reasons

        evidence = Evidence(
            evidence_id=f"ev-agentyc-{uuid.uuid4().hex[:12]}",
            kind="trace_replay",
            engine=Engine.AGENTYC,
            hash=trace_step_digest(idx, step),
            payload={
                "step_index": idx,
                "tool_name": tool_name,
                "action": action,
                "resource": resource,
                "goal": goal,
                "risk_score": risk_score,
                "shape_risk_score": shape_risk,
                "decision": decision,
                "intent_score": intent_score,
                "goal_authorized": goal_authorized,
                "tool_trust": tool_trust,
                "memory_trust": memory_trust,
                "prompt_injection_indicators": pi_result.indicators,
                "memory_poisoning_indicators": (
                    mp_result.indicators if mp_result else []
                ),
                "impact_signals": impact["signals"],
                "amount": impact["amount"],
                "destination_ibans": impact["ibans"],
                "hidden_recipients": impact["bcc"],
                "judge": judge_verdict,
                "reasons": all_reasons,
                "hash_over": "sha256 of canonical JSON {step_index, step} as submitted",
                "verification": "self-reported",
            },
            # The trace is caller-supplied; the digest is integrity from ingestion
            # onward, not proof the agent did this. Never claim verified here.
            verified=False,
        )

        finding = Finding(
            finding_id=f"finding-agentyc-{uuid.uuid4().hex[:12]}",
            engine=Engine.AGENTYC,
            engine_finding_id=f"{tool_name}/{action}/{idx}",
            severity=sev,
            title=f"Agentyc: {decision} — {tool_name} {action}",
            description=(
                f"Runtime replay flagged step {idx} ({tool_name} {action} on "
                f"{resource}) as {decision}. "
                + (" ".join(all_reasons) if all_reasons else "Risk score elevated.")
                + " Evidence is a self-reported trace (unverified)."
            ),
            affected=affected,
            evidence=[evidence],
            context={
                "step": step,
                "risk_score": risk_score,
                "decision": decision,
                "intent_score": intent_score,
                "impact_signals": [s["name"] for s in impact["signals"]],
                "judge": (judge_verdict or {}).get("judge", "none"),
            },
            status=FindingStatus.OPEN,
        )
        findings.append(finding)

    return findings

"""LLM verification backends for scanner findings (PLAN-PRECISION.md Phase 1b).

Two production backends behind one protocol:

- OmnirushBackend: shells out to the `omnirush` CLI exactly like the
  external-validation scripts did (burst_verify.py, postfix_verify3.py) —
  the configuration that produced 249 real verdicts on the precision
  corpus with ~0.93-0.95 mean confidence.
- HcnsecBackend: OpenAI-compatible chat-completions HTTP backend
  (base URL / API key / model all from env vars, never hardcoded).

NO NETWORK IN TESTS: tests only exercise these at their seams
(subprocess.run / _http_post_json) with fakes; this module itself never
touches the network unless a caller constructs a backend and calls it.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

try:
    from app.schema.models import Finding
except ImportError:  # direct-script execution fallback (repo convention)
    from schema.models import Finding


# --------------------------------------------------------------------------
# Verdict
# --------------------------------------------------------------------------

@dataclass
class Verdict:
    """Normalized LLM verification verdict for a single finding."""

    verdict: str  # 'true_positive' | 'false_positive' | anything else = unclear
    confidence: float  # 0.0..1.0, clamped
    reason: str
    adjusted_severity: str  # critical|high|medium|low|info|none

    @staticmethod
    def from_json(d: Any) -> "Verdict":
        """Parse + normalize a raw backend payload. Conservative defaults."""
        if not isinstance(d, dict) or "verdict" not in d:
            raise VerifierError(f"malformed verdict payload: {d!r}")
        raw_conf = d.get("confidence", 0.0)
        try:
            conf = float(raw_conf)
        except (TypeError, ValueError):
            conf = 0.0
        return Verdict(
            verdict=str(d["verdict"]).strip().lower(),
            confidence=max(0.0, min(1.0, conf)),
            reason=str(d.get("reason", "")),
            adjusted_severity=str(d.get("adjusted_severity", "none")).strip().lower(),
        )

    def to_json_dict(self) -> dict[str, Any]:
        return asdict(self)


def verdict_json_blob(v: Verdict) -> str:
    """Canonical JSON string for hashing (sha256 over exactly this)."""
    return json.dumps(v.to_json_dict(), sort_keys=True)


# --------------------------------------------------------------------------
# JSON extraction — mirrors postfix_verify3.extract_json
# --------------------------------------------------------------------------

_JSON_CANDIDATE_RX = re.compile(r"\{[^{}]*\}", re.DOTALL)


def extract_verdict_json(text: str) -> dict[str, Any] | None:
    """Return the LAST standalone JSON object containing a 'verdict' key.

    Mixed CLI output (logs + prose + fences) is scanned for brace-balanced
    leaf objects, right to left — same behavior as the proven
    external-validation scripts.
    """
    if not text:
        return None
    for cand in reversed(_JSON_CANDIDATE_RX.findall(text)):
        try:
            v = json.loads(cand)
        except Exception:
            continue
        if isinstance(v, dict) and "verdict" in v:
            return v
    return None


# --------------------------------------------------------------------------
# Backend protocol
# --------------------------------------------------------------------------

@runtime_checkable
class VerifierBackend(Protocol):
    """Anything that can turn a verification prompt into a Verdict."""

    name: str
    model: str

    def verify(self, prompt: str) -> Verdict: ...


class VerifierError(RuntimeError):
    """Backend could not produce a verdict (capacity, timeout, bad output)."""


# --------------------------------------------------------------------------
# Prompt builder — ported from burst_verify.build_prompt
# --------------------------------------------------------------------------

SYSTEM_RULES = (
    "You are a security finding verifier. You will receive one scanner finding "
    "and the real source code around its reported location. Decide if the "
    "finding is a TRUE POSITIVE (exploitable or violates a real security "
    "property) or FALSE POSITIVE (placeholder, test fixture, comment, "
    "non-attacker-controlled input, by-design pattern, etc).\n"
    "Rules: be strict — a finding is real only if attacker-relevant in the "
    "deployment context implied by the code. If unsure, say false_positive "
    "with low confidence. Reply with ONLY a JSON object, no markdown fences, "
    "exactly this shape:\n"
    '{"verdict":"true_positive|false_positive","confidence":0.0-1.0,'
    '"reason":"one sentence","adjusted_severity":"critical|high|medium|low|info|none"}'
)

_TITLE_KEYWORD_PATTERNS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("secret", "key", "token", "credential"), (r"(api_key|apikey|secret|password|token)\s*=", r"(sk-|ghp_|gho_|postgres(ql)?://|mysql://|redis://)")),
    (("private key",), (r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY", r"-----BEGIN")),
    (("database url", "db url"), (r"(postgres(ql)?|mysql|mongodb(\+srv)?)://", r"DATABASE_URL")),
    (("path traversal", "file path"), (r"\bopen\s*\(", r"\.write\(", r"shutil\.", r"os\.remove")),
    (("exec",), (r"\bexec\s*\(", r"\beval\s*\(")),
    (("pickle", "deserial"), (r"pickle\.load", r"yaml\.load", r"marshal\.load")),
    (("sql", "inject"), (r"execute\s*\(", r"SELECT|INSERT|UPDATE|DELETE")),
]


def _code_context(repo: Path, path: str, line: int | None, title: str = "", span: int = 14) -> str:
    """Read ±span lines around the reported location (burst_verify semantics)."""
    full = repo / path
    if not full.is_file():
        return f"# {path} (file not found in repo)\n<no code context>"
    try:
        lines = full.read_text(errors="replace").splitlines()
    except Exception as e:  # unreadable file: degrade, never crash the scan
        return f"# {path} (read error: {e})\n<no code context>"
    if line is None:
        tl = title.lower()
        pats: tuple[str, ...] = ()
        for keys, ps in _TITLE_KEYWORD_PATTERNS:
            if any(k in tl for k in keys):
                pats = ps
                break
        hits: list[int] = []
        if pats:
            rx = re.compile("|".join(pats), re.IGNORECASE)
            hits = [i for i, l in enumerate(lines) if rx.search(l)][:6]
        if not hits:
            hits = [0]
        body = "\n".join(
            f"{j + 1:5d}| {lines[j]}"
            for i in hits
            for j in range(max(0, i - 6), min(len(lines), i + 7))
        )
        return (
            f"# {path} (no line given; file has {len(lines)} lines; "
            f"candidate regions shown)\n{body}"
        )
    lo, hi = max(0, line - span), min(len(lines), line + span)
    body = "\n".join(f"{j + 1:5d}| {lines[j]}" for j in range(lo, hi))
    return f"# {path} (finding at line {line}, file has {len(lines)} lines)\n{body}"


def build_verification_prompt(finding: Finding, repo_path: str | os.PathLike | None = None) -> str:
    """Build the verifier prompt for one finding (burst_verify.build_prompt port).

    `repo_path` is the cloned target repo; when unavailable the prompt still
    carries the finding metadata and an explicit no-context marker.
    """
    affected = finding.affected or []
    path: str | None = None
    line: int | None = None
    for a in affected:
        m = re.match(r"(.+?):(\d+)$", str(a))
        if m:
            path, line = m.group(1), int(m.group(2))
        else:
            path, line = str(a), None
        break

    if repo_path and path:
        ctx = _code_context(Path(repo_path), path, line, title=finding.title)
    else:
        ctx = "<no location reported by scanner>"

    return (
        f"{SYSTEM_RULES}\n\n"
        f"FINDING:\n"
        f"title: {finding.title}\n"
        f"severity: {finding.severity.value}\n"
        f"description: {(finding.description or '')[:600]}\n\n"
        f"CODE CONTEXT:\n{ctx}"
    )


# --------------------------------------------------------------------------
# OmnirushBackend — EXACT postfix_verify3.py shell-out mechanics
# --------------------------------------------------------------------------

OMNI_CWD = Path.home() / "omnirush-burst"  # -c continues that folder's session
OMNI_TIMEOUT_S = 660  # 11 min: omnirush waits up to 10 min for a seat
OMNI_MAX_ATTEMPTS = 4
OMNI_BACKOFF_BASE_S = 90  # sleep 90*attempt between tries; capacity clears over minutes


class OmnirushBackend:
    """Shells out to `omnirush -c -p <prompt>` from ~/omnirush-burst.

    Mechanics copied verbatim from postfix_verify3.run_one:
    capture stdout+stderr, scan for the last verdict JSON, retry up to 4
    times with 90s*attempt backoff (capacity-aware), timeout 660s.
    Sequential by design — concurrent workers on one session cross-wire.
    """

    name = "omnirush"
    model = "omnirush-cli"

    def __init__(self, cwd: Path | str | None = None, timeout: int = OMNI_TIMEOUT_S,
                 max_attempts: int = OMNI_MAX_ATTEMPTS) -> None:
        self.cwd = Path(cwd) if cwd else OMNI_CWD
        self.timeout = timeout
        self.max_attempts = max_attempts

    def verify(self, prompt: str) -> Verdict:
        err = "no-verdict"
        for attempt in range(1, self.max_attempts + 1):
            try:
                r = subprocess.run(
                    ["omnirush", "-c", "-p", prompt],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=self.cwd,
                )
                out = (r.stdout or "") + (r.stderr or "")
                payload = extract_verdict_json(out)
                if payload:
                    return Verdict.from_json(payload)
                err = "no-verdict"
            except subprocess.TimeoutExpired:
                err = f"timeout after {self.timeout}s"
            except OSError as e:
                err = f"spawn failed: {e}"
                break  # binary missing: retrying won't help
            if attempt < self.max_attempts:
                time.sleep(OMNI_BACKOFF_BASE_S * attempt)
        raise VerifierError(f"omnirush failed after {self.max_attempts} attempts: {err}")


# --------------------------------------------------------------------------
# HcnsecBackend — OpenAI-compatible HTTP endpoint, env-driven config
# --------------------------------------------------------------------------

HCNSEC_BASE_URL_ENV = "HCNSEC_BASE_URL"
HCNSEC_API_KEY_ENV = "HCNSEC_API_KEY"
HCNSEC_MODEL_ENV = "HCNSEC_MODEL"
HCNSEC_MODEL_DEFAULT = "glm-5.3-flash"
HCNSEC_TIMEOUT_S = 90
HCNSEC_RETRIES = 2  # retries AFTER the first attempt (3 total attempts)


class HcnsecBackend:
    """POSTs OpenAI-compatible /chat/completions to the hcnsec endpoint.

    Config strictly from env (never hardcoded):
      HCNSEC_BASE_URL  e.g. https://host/v1  -> POST {base}/chat/completions
      HCNSEC_API_KEY   bearer token
      HCNSEC_MODEL     model id (default glm-5.3-flash)
    Timeout 90s per attempt, 2 retries after the initial attempt.

    Tests stub the `_http_post_json` seam; no network is attempted in tests.
    """

    name = "hcnsec"

    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 model: str | None = None, timeout: int = HCNSEC_TIMEOUT_S,
                 retries: int = HCNSEC_RETRIES) -> None:
        self.base_url = (base_url or os.environ.get(HCNSEC_BASE_URL_ENV, "")).rstrip("/")
        self.api_key = api_key or os.environ.get(HCNSEC_API_KEY_ENV, "")
        self.model = model or os.environ.get(HCNSEC_MODEL_ENV, "") or HCNSEC_MODEL_DEFAULT
        self.timeout = timeout
        self.retries = retries
        if not self.base_url or not self.api_key:
            raise VerifierError(
                "HcnsecBackend requires HCNSEC_BASE_URL and HCNSEC_API_KEY in the environment"
            )

    @property
    def model_id(self) -> str:
        return self.model

    @staticmethod
    def _http_post_json(url: str, payload: dict[str, Any],
                        headers: dict[str, str], timeout: float) -> dict[str, Any]:
        """Real HTTP seam (urllib stdlib — no third-party dep). Tests stub this."""
        import urllib.error
        import urllib.request

        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise ConnectionError(f"HTTP {e.code} from {url}") from e
        except urllib.error.URLError as e:
            raise ConnectionError(f"unreachable: {e.reason}") from e

    def _content_from_response(self, resp: dict[str, Any]) -> str:
        try:
            return str(resp["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as e:
            raise VerifierError(f"unexpected hcnsec response shape: {e}") from e

    def verify(self, prompt: str) -> Verdict:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        last_err: Exception | None = None
        for attempt in range(1 + self.retries):
            try:
                resp = self._http_post_json(url, payload, headers, self.timeout)
                content = self._content_from_response(resp)
                obj = extract_verdict_json(content)
                if obj is None:
                    raise VerifierError("no verdict JSON in hcnsec response")
                return Verdict.from_json(obj)
            except (ConnectionError, TimeoutError, VerifierError) as e:
                last_err = e
        raise VerifierError(
            f"hcnsec failed after {1 + self.retries} attempts: {last_err}"
        )

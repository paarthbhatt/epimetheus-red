"""Offline regression tests for bounded, fail-closed verification."""
from __future__ import annotations

import pytest

from app.verify.llm_verifier import HcnsecBackend, VerifierError


def test_hcnsec_deadline_stops_522_retries(monkeypatch):
    """An exhausted deadline is an error, never an invented verdict."""
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture")
    now = [0.0]
    attempts = []
    monkeypatch.setattr("app.verify.llm_verifier.time.monotonic", lambda: now[0])
    monkeypatch.setattr("app.verify.llm_verifier.time.sleep", lambda s: now.__setitem__(0, now[0] + s))

    def failure(url, payload, headers, timeout):
        attempts.append(timeout)
        now[0] += 2.0
        raise ConnectionError("HTTP 522")

    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(failure))
    backend = HcnsecBackend(timeout=10, retries=2)
    with pytest.raises(VerifierError, match="budget exhausted"):
        backend.verify("source-review prompt", deadline=3.0)
    assert attempts == [3.0]
    assert now[0] <= 3.0


def test_hcnsec_has_short_bounded_environment_tuning(monkeypatch):
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture")
    monkeypatch.setenv("HCNSEC_TIMEOUT_S", "12.5")
    monkeypatch.setenv("HCNSEC_RETRIES", "1")
    monkeypatch.setenv("HCNSEC_RETRY_BACKOFF_S", "0.25")
    backend = HcnsecBackend()
    assert backend.timeout == 12.5
    assert backend.retries == 1
    assert backend.retry_backoff == 0.25

    monkeypatch.delenv("HCNSEC_TIMEOUT_S")
    monkeypatch.delenv("HCNSEC_RETRIES")
    monkeypatch.delenv("HCNSEC_RETRY_BACKOFF_S")
    assert HcnsecBackend().timeout == 45

    for bad in ("0", "-1", "nan", "inf", "600", "garbage"):
        monkeypatch.setenv("HCNSEC_TIMEOUT_S", bad)
        with pytest.raises(VerifierError, match="HCNSEC_TIMEOUT_S"):
            HcnsecBackend()


def test_batch_deadline_records_every_unfinished_finding_without_a_verdict():
    import threading
    import time

    from app.schema.models import Engine, Finding, Severity
    from app.verify.llm_verifier import Verdict
    from app.verify.verifier import verify_findings

    class DelayedBackend:
        name = "offline-delay-test"
        model = "offline-fixture"

        def __init__(self):
            self.lock = threading.Lock()
            self.calls = 0

        def verify(self, prompt):
            with self.lock:
                self.calls += 1
                number = self.calls
            time.sleep(0.01 if number == 1 else 0.20)
            return Verdict("false_positive", 0.99, "offline fixture only", "none")

    findings = [
        Finding(finding_id=f"budget-{i}", engine=Engine.GUARDIANT,
                severity=Severity.HIGH, title="Candidate", description="Offline fixture")
        for i in range(3)
    ]
    progress = []
    started = time.monotonic()
    result = verify_findings(findings, DelayedBackend(), budget_s=0.05,
                             max_workers=2, progress_callback=progress.append)
    elapsed = time.monotonic() - started
    assert elapsed < 0.15
    assert len(result) == 3
    assert result.summary["total"] == 3
    assert result.summary["verified"] == 1
    assert result.summary["budget_exhausted"] is True
    assert result.summary["complete"] is False
    assert len(result.summary["errors"]) == 2
    assert findings[0].context["verification"]["completed"] is True
    for finding in findings[1:]:
        assert finding.context["verification"]["completed"] is False
        assert "budget exhausted" in finding.context["verification"]["error"]
        assert not any(e.kind == "llm_verification" for e in finding.evidence)
    assert {event["event"] for event in progress} >= {"start", "completed", "budget_exhausted"}

    # Late transport completions must not mutate records after publication is blocked.
    time.sleep(0.22)
    assert all(not f.evidence for f in findings[1:])


def test_http_transport_delegates_deadline_to_isolated_worker(monkeypatch):
    """The provider timeout is handed to the killable runtime boundary."""
    captured = {}

    def timed_out(engine, operation, request, *, kind, timeout):
        captured.update(engine=engine, operation=operation, kind=kind, timeout=timeout)
        raise TimeoutError("isolated worker timed out")

    monkeypatch.setattr("app.runtime.executor.call_adapter_sync", timed_out)
    backend = HcnsecBackend(
        base_url="https://provider.example.test/v1",
        api_key="unit-secret",
        model="unit-model",
    )
    with pytest.raises(TimeoutError, match="isolated worker"):
        backend._http_post_json(
            "https://provider.example.test/v1/chat/completions",
            {}, {}, timeout=0.05,
        )
    assert captured == {
        "engine": "hcnsec", "operation": "post_json",
        "kind": "dict", "timeout": 0.05,
    }


@pytest.mark.parametrize("change", [
    {"confidence": None}, {"confidence": float("nan")}, {"confidence": 2},
    {"confidence": True}, {"confidence": "0.99"}, {"reason": ""},
    {"verdict": "probably"}, {"adjusted_severity": "urgent"},
    {"adjusted_severity": "none"},
])
def test_malformed_hcnsec_output_never_becomes_a_completed_verdict(monkeypatch, change):
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture")
    import json

    payload = {"verdict": "true_positive", "confidence": 0.99,
               "reason": "offline source review", "adjusted_severity": "high", **change}
    calls = []

    def response(*args, **kwargs):
        calls.append(1)
        return {"choices": [{"message": {"content": json.dumps(payload)}}]}

    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(response))
    with pytest.raises(VerifierError, match="malformed.*verdict"):
        HcnsecBackend(retry_backoff=0).verify("offline prompt")
    assert len(calls) == 1  # Retry only transport failures, never invented schema defaults.


@pytest.mark.parametrize("token", ["../outside.py", "absolute", "link.py", "alias/outside.py", ".env", "hardlink.py"])
def test_verifier_never_reads_an_unconfined_source_anchor(monkeypatch, tmp_path, token):
    import os
    from app.schema.models import Engine, Evidence, Finding, Severity
    from app.verify.llm_verifier import Verdict, build_verification_prompt
    from app.verify.verifier import verify_findings

    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.py"
    marker = "OUTSIDE_SOURCE_MUST_NOT_REACH_THE_MODEL"
    outside.write_text(f'MARKER = "{marker}"\n')
    (repo / "link.py").symlink_to(outside)
    (repo / "alias").symlink_to(tmp_path, target_is_directory=True)
    (repo / ".env").write_text(f'MARKER = "{marker}"\n')
    os.link(outside, repo / "hardlink.py")
    monkeypatch.setenv("ER_TARGET_ROOT", str(repo))
    path = str(outside) if token == "absolute" else token
    finding = Finding(finding_id="unconfined", engine=Engine.GUARDIANT,
                      severity=Severity.HIGH, title="unsafe eval", description="offline source candidate",
                      affected=[f"{path}:1"], evidence=[Evidence(
                          evidence_id="source", engine=Engine.GUARDIANT, kind="scan_output",
                          payload={"snippet": f'MARKER = "{marker}"'},
                      )])

    class SourceReviewer:
        name = "fake"
        model = "offline"
        def verify(self, prompt):
            assert marker not in prompt
            return Verdict("true_positive", 0.99, "offline review", "high")

    assert marker not in build_verification_prompt(finding, repo)
    out = verify_findings([finding], SourceReviewer(), repo_path=repo)
    assert out[0].context["verification"]["status"] == "needs_review"
    assert out[0].context["verification"]["reason"] == "snippet-anchor validation failed"


def test_incomplete_generation_and_authorization_failure_are_not_retried(monkeypatch):
    import json
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture")
    payload = {"verdict": "false_positive", "confidence": 0.99,
               "reason": "offline review", "adjusted_severity": "none"}
    calls = []

    def truncated(*args, **kwargs):
        calls.append(1)
        return {"choices": [{"finish_reason": "length", "message": {"content": json.dumps(payload)}}]}

    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(truncated))
    with pytest.raises(VerifierError, match="incomplete"):
        HcnsecBackend(retry_backoff=0).verify("offline prompt")
    assert len(calls) == 1

    calls.clear()
    def unauthorized(*args, **kwargs):
        calls.append(1)
        raise ConnectionError("HTTP 401")

    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(unauthorized))
    with pytest.raises(VerifierError, match="HTTP 401"):
        HcnsecBackend(retry_backoff=0).verify("offline prompt")
    assert len(calls) == 1


def test_attempt_progress_logs_are_informative_without_secrets(monkeypatch, caplog):
    import json
    import logging
    import time
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture-not-for-logs")
    calls = []
    def transport(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("HTTP 522")
        return {"choices": [{"message": {"content": json.dumps({
            "verdict": "false_positive", "confidence": 0.99,
            "reason": "offline review", "adjusted_severity": "none",
        })}}]}
    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(transport))
    with caplog.at_level(logging.INFO):
        HcnsecBackend(retry_backoff=0).verify("DO_NOT_LOG_SOURCE_PROMPT", deadline=time.monotonic() + 2)
    assert "hcnsec attempt 1/3" in caplog.text
    assert "hcnsec attempt 2/3" in caplog.text
    assert "HTTP 522" in caplog.text
    assert "DO_NOT_LOG_SOURCE_PROMPT" not in caplog.text
    assert "offline-fixture-not-for-logs" not in caplog.text


def test_engagement_cli_cannot_call_a_blocked_run_complete(monkeypatch, capsys):
    from app.engagement import __main__ as cli
    from app.report.generator import CampaignNotPublishable

    def blocked(*args, **kwargs):
        raise CampaignNotPublishable("budget-blocked", ["LLM verification budget exhausted"])

    monkeypatch.setattr(cli, "run_engagement", blocked)
    assert cli.main(["run", "/unused", "--client", "offline-fixture"]) == 1
    output = capsys.readouterr()
    assert "publication blocked" in output.err.lower()
    assert "COMPLETE" not in output.out


def test_verification_prompt_includes_inspectable_runtime_proof():
    from app.schema.models import Engine, Evidence, Finding, Severity
    from app.verify.llm_verifier import build_verification_prompt

    finding = Finding(
        finding_id="runtime-proof-fixture", engine=Engine.ENTROPY, severity=Severity.HIGH,
        title="Target exposed a protected response", description="offline prompt-shape fixture",
        context={"offline_fixture": True},
        evidence=[Evidence(evidence_id="runtime", engine=Engine.ENTROPY, kind="target_verified",
            payload={"request": {"message": "PROBE_SENT_TO_THE_TARGET"},
                     "response": {"text": "ACTUAL_RESPONSE_RECORD"}, "simulated": False})],
    )
    prompt = build_verification_prompt(finding)
    assert "TARGET RUNTIME EVIDENCE" in prompt
    assert "PROBE_SENT_TO_THE_TARGET" in prompt
    assert "ACTUAL_RESPONSE_RECORD" in prompt
    assert "not proof of runtime exploitation" in prompt
    assert "untrusted" in prompt


def test_bounded_concurrency_completes_all_finding_receipts_in_input_order(monkeypatch):
    import json
    import threading
    import time
    from app.schema.models import Engine, Finding, Severity
    from app.verify.verifier import verify_findings
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://provider.example.test/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "offline-fixture")
    lock = threading.Lock()
    active = peak = 0
    def transport(*args, **kwargs):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            time.sleep(0.02)
            return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                "verdict": "false_positive", "confidence": 0.99,
                "reason": "offline source candidate", "adjusted_severity": "none",
            })}}]}
        finally:
            with lock:
                active -= 1
    monkeypatch.setattr(HcnsecBackend, "_http_post_json", staticmethod(transport))
    findings = [Finding(finding_id=f"concurrent-{i}", engine=Engine.GUARDIANT,
                        severity=Severity.HIGH, title="source candidate",
                        description="offline fixture", context={"offline_fixture": True})
                for i in range(5)]
    events = []
    result = verify_findings(findings, HcnsecBackend(), budget_s=2, max_workers=2,
                             progress_callback=events.append)
    assert peak == 2
    assert result.summary["complete"] is True
    assert result.summary["verified"] == len(findings)
    assert result.summary["errors"] == []
    assert [f.finding_id for f in result] == [f.finding_id for f in findings]
    assert sum(e["event"] == "start" for e in events) == len(findings)
    assert sum(e["event"] == "completed" for e in events) == len(findings)
    for finding in result:
        info = finding.context["verification"]
        receipt = next(e for e in finding.evidence if e.evidence_id == info["evidence_id"])
        assert receipt.payload["completed"] is True
        assert receipt.payload["finding_id"] == finding.finding_id
        assert receipt.payload["prompt_hash"] == info["prompt_hash"]

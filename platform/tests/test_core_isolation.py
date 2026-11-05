"""Harmless OS-boundary and subprocess-lifecycle tests; never contact providers."""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import pytest

from app.runtime import sandbox


@pytest.fixture(autouse=True)
def safe_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("ER_EXECUTION_MODE", "hardened")
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    monkeypatch.setenv("ADMIN_API_KEY", "ADMIN_CANARY_NOT_A_REAL_CREDENTIAL")
    monkeypatch.setenv("HCNSEC_API_KEY", "PROVIDER_CANARY_NOT_A_REAL_CREDENTIAL")
    monkeypatch.setenv("GUARDIANT_ENABLE_AI", "0")


def executor_module():
    import importlib.util
    assert importlib.util.find_spec("app.runtime.executor"), "engine execution needs a subprocess boundary"
    from app.runtime import executor
    return executor


def test_sandbox_shape_never_inherits_the_api_environment():
    kwargs = sandbox.sandbox_kwargs()
    assert "env" in kwargs, "rlimits alone are not environment isolation"
    assert "ADMIN_API_KEY" not in kwargs["env"]
    assert "HCNSEC_API_KEY" not in kwargs["env"]
    assert kwargs["start_new_session"] is True


def test_unavailable_boundary_fails_closed(monkeypatch, tmp_path):
    executor = executor_module()
    monkeypatch.setattr(executor, "boundary_binary", lambda: None)
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(executor.IsolationRefused, match="boundary"):
        asyncio.run(executor.run_isolated_command([sys.executable, "-c", "print('not-run')"], repo_path=repo))


def test_real_hardened_probe_cannot_see_canaries_or_egress(tmp_path):
    executor = executor_module()
    if executor.boundary_binary() is None:
        pytest.skip("bubblewrap not installed; fail-closed behavior is tested separately")
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside_canary"
    outside.write_text("OUTSIDE_CANARY_NOT_A_SECRET")
    (repo / ".env").write_text("CREDENTIAL_CANARY_NOT_A_SECRET")
    (repo / "source.txt").write_text("SOURCE_CANARY_ALLOWED")
    probe = repo / "probe.py"
    probe.write_text(
        "import json,os,pathlib,socket\n"
        f"repo=pathlib.Path({str(repo)!r})\n"
        f"outside=pathlib.Path({str(outside)!r})\n"
        "try:\n outside.read_text(); readable=True\n"
        "except OSError:\n readable=False\n"
        "try:\n (repo/'mutated').write_text('no'); writable=True\n"
        "except OSError:\n writable=False\n"
        "try:\n socket.create_connection(('1.1.1.1',443),timeout=.2); egress=True\n"
        "except OSError:\n egress=False\n"
        "print(json.dumps({'source':(repo/'source.txt').read_text(),"
        "'outside_readable':readable,'target_writable':writable,'egress':egress,"
        "'credential_file':(repo/'.env').exists(),'admin_env':'ADMIN_API_KEY' in os.environ,"
        "'provider_env':'HCNSEC_API_KEY' in os.environ,'parent_home':pathlib.Path('/home/batman/.hermes').exists()}))\n"
    )
    result = asyncio.run(executor.run_isolated_command([sys.executable, str(probe)], repo_path=repo, timeout=10))
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    observed = json.loads(result.stdout)
    assert observed.pop("source") == "SOURCE_CANARY_ALLOWED"
    assert not any(observed.values()), observed
    assert result.execution["mode"] == "hardened"
    assert result.execution["boundary"] == "bubblewrap"
    assert not (repo / "mutated").exists()
    assert outside.read_text() == "OUTSIDE_CANARY_NOT_A_SECRET"


def test_explicit_local_unsafe_is_never_labelled_hardened(monkeypatch, tmp_path):
    executor = executor_module()
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    monkeypatch.setattr(executor, "boundary_binary", lambda: None)
    repo = tmp_path / "repo"
    repo.mkdir()
    result = asyncio.run(executor.run_isolated_command([sys.executable, "-c", "print('unsafe-mode-canary')"], repo_path=repo))
    assert result.returncode == 0
    assert result.execution["mode"] == "local_unsafe"
    assert result.execution["publishable"] is False
    assert result.execution["boundary"] == "none"


@pytest.mark.parametrize("cancel", [False, True])
def test_timeout_and_cancellation_kill_the_process_group(monkeypatch, tmp_path, cancel):
    executor = executor_module()
    # Explicit unsafe mode makes a harmless heartbeat observable to this test;
    # the hardened probe above tests host-file denial separately.
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    repo = tmp_path / "repo"
    repo.mkdir()
    heartbeat = tmp_path / "heartbeat"
    child = "import pathlib,time; p=pathlib.Path(%r);\nwhile True: p.write_text(str(time.time())); time.sleep(.03)" % str(heartbeat)
    leader = "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',%r]); time.sleep(30)" % child

    async def exercise():
        task = asyncio.create_task(executor.run_isolated_command([sys.executable, "-c", leader], repo_path=repo, timeout=.4 if not cancel else 30))
        if cancel:
            for _ in range(200):
                if heartbeat.exists():
                    break
                await asyncio.sleep(.01)
            assert heartbeat.exists(), "child did not start"
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        else:
            with pytest.raises(TimeoutError):
                await task
    asyncio.run(exercise())
    assert heartbeat.exists()
    before = heartbeat.read_text()
    time.sleep(.15)
    assert heartbeat.read_text() == before, "descendant survived group cleanup"


def test_untrusted_stdout_is_capped(monkeypatch, tmp_path):
    executor = executor_module()
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(executor.IsolationRefused, match="output"):
        asyncio.run(executor.run_isolated_command([sys.executable, "-c", "import sys; sys.stdout.write('x'*200000)"], repo_path=repo, max_output_bytes=8192))


@pytest.mark.parametrize("adapter", ["guardiant_fallback", "taint_py"])
def test_source_scans_run_in_a_real_worker(tmp_path, adapter):
    import importlib
    module = importlib.import_module("app.adapters." + adapter)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("import os\nfrom flask import Flask, request\napp=Flask(__name__)\n@app.route('/run')\ndef unsafe():\n    command=request.args.get('cmd')\n    os.system(command)\ndef cli():\n    command=input()\n    os.system(command)\n")
    import inspect
    raw = module.scan({"repo_path": str(repo)})
    findings = asyncio.run(raw) if inspect.isawaitable(raw) else raw
    assert findings, "the canary program must produce a private diagnostic"
    for finding in findings:
        assert "execution" in finding.context, "source parsing did not cross the worker boundary"
        receipt = finding.context["execution"]
        assert receipt["mode"] == "hardened"
        assert receipt["boundary"] == "bubblewrap"
        assert receipt["worker_pid"] != os.getpid()
        assert receipt["process_group_cleanup"] is True
        assert receipt["isolation_satisfied"] is True
        assert receipt["publishable"] is True, "the boundary receipt is publication-eligible"
        from app.claims import is_shipped
        assert is_shipped(finding) is False, "a safe boundary does not make a scanner candidate shippable"


def test_discovery_runs_in_a_worker(tmp_path):
    from app.discovery.scanner import discover_surface
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("from fastapi import FastAPI\napp=FastAPI(title='Canary')\n")
    result = discover_surface(repo)
    assert result["execution"]["worker_pid"] != os.getpid()
    assert result["execution"]["boundary"] == "bubblewrap"


def test_adapter_imports_do_not_execute_the_engine_in_the_api_process():
    # Inspect a fresh interpreter, not test-order-sensitive sys.modules state.
    code = "from app.adapters import entropy,agentyc,leviathan; import sys,json; print(json.dumps({'entropy': 'entropy.core.engine' in sys.modules, 'agentyc': 'agentyc_detection' in sys.modules, 'leviathan': 'engine.campaign' in sys.modules}))"
    import subprocess
    result = subprocess.run([sys.executable, "-c", code], env=sandbox.minimal_env(), capture_output=True, check=True)
    assert not any(json.loads(result.stdout).values()), "engine imports executed in the API process"


def test_inprocess_callable_is_refused_instead_of_unsafe_fallback(tmp_path):
    executor = executor_module()
    with pytest.raises(executor.IsolationRefused, match="callables"):
        asyncio.run(executor.call_adapter("entropy", "campaign", {"target_model": lambda prompt: "not-run"}))


def test_private_execution_helpers_cannot_bypass_the_worker():
    from app.adapters import entropy, atreides
    executor = executor_module()
    with pytest.raises(executor.IsolationRefused):
        entropy._resolve_target({"target_model": lambda prompt: "not-run"})
    with pytest.raises(executor.IsolationRefused):
        asyncio.run(atreides._probe_stdio("/usr/bin/true", [], None, 0.1))


def test_hardened_provider_target_is_explicitly_refused(tmp_path):
    executor = executor_module()
    with pytest.raises(executor.IsolationRefused, match="egress"):
        asyncio.run(executor.call_adapter("atreides", "campaign", {"mcp_endpoint": "http://127.0.0.1:1"}))


def test_unsafe_campaign_is_labeled_and_never_publishable(monkeypatch, tmp_path):
    from app.campaign import runner
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    repo = tmp_path / "repo"
    repo.mkdir()
    async def empty(*args, **kwargs):
        return []
    for module, operation in ((runner.guardiant, "scan"), (runner.guardiant_fallback, "scan"), (runner.taint_py, "scan_async"), (runner.entropy, "campaign"), (runner.leviathan, "campaign")):
        if module is not None:
            monkeypatch.setattr(module, operation, empty)
    result = asyncio.run(runner.run_campaign({"repo_path": str(repo)}, verify=False))
    assert result["execution"]["mode"] == "local_unsafe"
    assert result["publishable"] is False
    assert any("unsafe" in reason for reason in result["degraded_reasons"])


def test_parent_import_availability_flag_does_not_skip_worker(monkeypatch):
    from app.campaign import runner
    calls = []
    async def observed(*args, **kwargs):
        calls.append("worker_entrypoint")
        return []
    monkeypatch.setattr(runner.entropy, "_ENTROPY_AVAILABLE", False)
    monkeypatch.setattr(runner.entropy, "campaign", observed)
    result = asyncio.run(runner.run_campaign({"prompts": ["canary prompt"]}, verify=False))
    assert calls == ["worker_entrypoint"]


def test_runner_deadline_cleans_up_the_real_worker(monkeypatch, tmp_path):
    from app.campaign import runner
    executor = executor_module()
    monkeypatch.setenv("ER_ENGINE_TIMEOUT_SECONDS", "0.3")
    repo = tmp_path / "repo"
    repo.mkdir()
    receipts = []
    async def blocked(*args, **kwargs):
        return await executor.run_isolated_command([sys.executable, "-c", "import time; time.sleep(60)"], repo_path=repo, timeout=120)
    async def empty(*args, **kwargs):
        return []
    monkeypatch.setattr(runner.guardiant, "scan", blocked)
    monkeypatch.setattr(runner.entropy, "campaign", empty)
    monkeypatch.setattr(runner.leviathan, "campaign", empty)
    start = time.monotonic()
    result = asyncio.run(runner.run_campaign({"repo_path": str(repo)}, verify=False))
    assert time.monotonic() - start < 5
    assert result["publishable"] is False
    workers = result["execution"]["workers"]
    assert workers and workers[0]["process_group_cleanup"]
    with pytest.raises(ProcessLookupError):
        os.kill(workers[0]["worker_pid"], 0)

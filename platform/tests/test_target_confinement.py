"""Host-file-read regressions: no secrets or real providers are used here."""
from pathlib import Path

import pytest

from app.runtime import targets
from app.runtime.targets import TargetRefused, allowed_roots, resolve_target


@pytest.fixture(autouse=True)
def scoped_tmp_targets(monkeypatch, tmp_path):
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    monkeypatch.setenv("ER_EXECUTION_MODE", "hardened")


@pytest.mark.parametrize("path", ["/etc/ssl", "/proc/self", "/usr/share"])
def test_system_descendants_are_refused_even_under_an_allowlisted_parent(monkeypatch, path):
    monkeypatch.setenv("ER_TARGET_ROOT", "/")
    with pytest.raises(TargetRefused):
        resolve_target(path)


def test_hardened_paths_require_an_explicit_allowlist(monkeypatch, tmp_path):
    monkeypatch.delenv("ER_TARGET_ROOT", raising=False)
    monkeypatch.delenv("ER_EXECUTION_MODE", raising=False)
    with pytest.raises(TargetRefused, match="ER_TARGET_ROOT"):
        resolve_target(tmp_path)


def test_invalid_root_config_does_not_become_unrestricted(monkeypatch, tmp_path):
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path / "missing"))
    with pytest.raises(TargetRefused, match="ER_TARGET_ROOT"):
        allowed_roots()


def test_allowlisted_customer_repo_is_accepted(monkeypatch, tmp_path):
    root = tmp_path / "customers"
    repo = root / "one"
    repo.mkdir(parents=True)
    monkeypatch.setenv("ER_TARGET_ROOT", str(root))
    assert resolve_target(repo) == repo.resolve()


def test_symlinked_repo_alias_cannot_escape_the_root(monkeypatch, tmp_path):
    root = tmp_path / "customers"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (root / "alias").symlink_to(outside, target_is_directory=True)
    monkeypatch.setenv("ER_TARGET_ROOT", str(root))
    with pytest.raises(TargetRefused):
        resolve_target(root / "alias")


@pytest.mark.parametrize("alias", ["path", "target", "repo_path"])
def test_every_repo_alias_is_checked(monkeypatch, tmp_path, alias):
    assert hasattr(targets, "confine_target"), "all repository aliases need one boundary"
    root = tmp_path / "customers"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    monkeypatch.setenv("ER_TARGET_ROOT", str(root))
    with pytest.raises(TargetRefused):
        targets.confine_target({alias: str(outside)})


def test_conflicting_aliases_fail_instead_of_restoring_a_refused_repo(tmp_path):
    assert hasattr(targets, "confine_target")
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(TargetRefused):
        targets.confine_target({"repo_path": str(repo), "target": "/etc"})
    config = {"path": str(repo)}
    result = targets.confine_target(config)
    assert result == {"repo_path": str(repo.resolve())}
    assert config == {"path": str(repo)}


@pytest.mark.parametrize("directory", [False, True])
def test_source_links_cannot_read_an_outside_canary(monkeypatch, tmp_path, directory):
    assert hasattr(targets, "snapshot_target"), "target snapshots must not follow links"
    repo = tmp_path / "repo"
    outside = tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    (outside / "outside.py").write_text("OUTSIDE_CANARY_NOT_SOURCE = True\n")
    if directory:
        (repo / "escape").symlink_to(outside, target_is_directory=True)
    else:
        (repo / "escape.py").symlink_to(outside / "outside.py")
    monkeypatch.setenv("ER_TARGET_ROOT", str(repo))
    with pytest.raises(TargetRefused):
        targets.snapshot_target(repo, tmp_path / "snapshot")


def test_snapshot_is_regular_read_only_and_omits_credentials(tmp_path):
    assert hasattr(targets, "snapshot_target")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("SOURCE_CANARY = True\n")
    (repo / ".env").write_text("NOT_A_REAL_KEY=credential_canary\n")
    (repo / ".ssh").mkdir()
    (repo / ".ssh" / "canary").write_text("credential_canary")
    snapshot = tmp_path / "snapshot"
    targets.snapshot_target(repo, snapshot)
    assert (snapshot / "app.py").read_text() == "SOURCE_CANARY = True\n"
    assert not (snapshot / ".env").exists()
    assert not (snapshot / ".ssh").exists()
    assert (snapshot / "app.py").stat().st_mode & 0o222 == 0


def test_secure_read_refuses_a_link_swapped_after_listing(tmp_path):
    assert hasattr(targets, "read_source_text")
    repo = tmp_path / "repo"
    repo.mkdir()
    source = repo / "app.py"
    source.write_text("SOURCE_CANARY = True\n")
    outside = tmp_path / "outside.py"
    outside.write_text("OUTSIDE_CANARY_NOT_SOURCE = True\n")
    source.unlink()
    source.symlink_to(outside)
    with pytest.raises(TargetRefused):
        targets.read_source_text(repo, source)


def test_hardlinked_source_cannot_alias_a_host_file(tmp_path):
    assert hasattr(targets, "snapshot_target")
    import os
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("OUTSIDE_CANARY_NOT_SOURCE = True\n")
    os.link(outside, repo / "escape.py")
    with pytest.raises(TargetRefused):
        targets.snapshot_target(repo, tmp_path / "snapshot")


@pytest.mark.parametrize("relative", ["/etc/hostname", "../outside.py", "dir/../../outside.py"])
def test_read_target_text_refuses_absolute_or_traversal(tmp_path, relative):
    assert hasattr(targets, "read_target_text"), "verifier/provenance needs one confined read helper"
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(TargetRefused):
        targets.read_target_text(repo, relative)


def test_read_target_text_positive_and_symlink_negative(tmp_path):
    assert hasattr(targets, "read_target_text")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("SOURCE_CANARY = True\n")
    outside = tmp_path / "outside.py"
    outside.write_text("OUTSIDE_CANARY_NOT_SOURCE = True\n")
    (repo / "link.py").symlink_to(outside)
    assert targets.read_target_text(repo, "app.py") == "SOURCE_CANARY = True\n"
    with pytest.raises(TargetRefused):
        targets.read_target_text(repo, "link.py")


@pytest.mark.parametrize("alias", ["path", "target", "repo_path", "cwd"])
def test_campaign_refusal_is_terminal_before_any_adapter(monkeypatch, tmp_path, alias):
    import asyncio
    from app.campaign import runner
    repo = tmp_path / "repo"
    repo.mkdir()
    calls = []

    async def spy(*args, **kwargs):
        calls.append("engine")
        return []

    for module, operation in ((runner.guardiant, "scan"), (runner.guardiant_fallback, "scan"), (runner.taint_py, "scan_async"), (runner.entropy, "evaluate"), (runner.leviathan, "campaign"), (runner.agentyc, "campaign"), (runner.atreides, "campaign")):
        if module is not None:
            monkeypatch.setattr(module, operation, spy)
    config = {"repo_path": str(repo), alias: "/etc/ssl"}
    result = asyncio.run(runner.run_campaign(config, verify=False))
    assert calls == [], "a rejected alias reached an engine"
    assert result["publishable"] is False
    assert result["target_refused"] is True
    assert result["findings"] == 0


@pytest.mark.parametrize("scanner", ["taint", "discovery"])
def test_direct_source_reader_never_follows_a_link(monkeypatch, tmp_path, scanner):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("from fastapi import FastAPI\nHOST_SECRET_CANARY = FastAPI(title='HOST_SECRET_CANARY')\n")
    link = repo / "escape.py"
    link.symlink_to(outside)
    if scanner == "taint":
        from app.adapters.taint_py import analyze_file
        with pytest.raises(TargetRefused):
            analyze_file(link)
    else:
        from app.discovery.scanner import RepoSurfaceScanner
        with pytest.raises(TargetRefused):
            RepoSurfaceScanner(repo).scan()

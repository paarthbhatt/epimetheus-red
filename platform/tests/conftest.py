"""Shared collection guards and hermetic environment for the test suite.

Policies enforced here so the suite cannot pass by accident:

1. Tests never call a real LLM provider. ``HCNSEC_*`` is stripped, so campaign
   verification deterministically exercises the honest "no backend" path.
2. Tests are not authenticated by default (``ER_AUTH_ALLOW_ANON=1``) because
   most of them predate the auth gate. Tests that exercise auth set
   ``ER_API_KEY`` themselves via monkeypatch, which always wins.
3. Optional engine coverage is decided by checkout presence, never by
   parent-process import flags: engine modules are imported only inside
   subprocess workers, so their module-level ``_*_AVAILABLE`` flags are False
   in the API process even when the submodule is installed.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

if os.environ.get("ER_RUN_PROVIDER_INTEGRATION") != "1":
    for _secret in ("HCNSEC_BASE_URL", "HCNSEC_API_KEY", "HCNSEC_MODEL"):
        os.environ.pop(_secret, None)

os.environ.pop("ER_API_KEY", None)
os.environ["ER_AUTH_ALLOW_ANON"] = "1"
# Keep test runs out of the operator's real store.
os.environ.setdefault(
    "ER_DB_PATH", str(Path(tempfile.mkdtemp(prefix="epimetheus-tests-")) / "epimetheus.db")
)

_ENGINES_DIR = Path(__file__).resolve().parents[2] / "engines"


def engine_checked_out(name: str) -> bool:
    """True when the engine submodule is present on disk.

    Parent-process ``_AGENTYC_AVAILABLE``-style flags are always False under
    worker isolation, so they cannot be used to decide whether a test can run.
    """
    try:
        return (_ENGINES_DIR / name).is_dir()
    except OSError:
        return False


@pytest.fixture(autouse=True)
def _confinement_defaults(monkeypatch, tmp_path):
    """Give every test a scoped ER_TARGET_ROOT covering its tmp dir + demo checkouts.

    Individual tests override or delete the variable when they exercise the
    refusal paths. On Windows (no bubblewrap/openat) the suite exercises the
    explicit local_unsafe mode so worker round-trips still run; hardened
    boundary tests remain Linux-CI-only.
    """
    from tests.demo_paths import demo_hardened_path, demo_target_path

    roots = [tmp_path, Path(tempfile.gettempdir())]
    extra = [
        demo_target_path(),
        demo_hardened_path(),
        Path(__file__).resolve().parent.parent.parent,
        Path(__file__).resolve().parent.parent.parent / "external-validation" / "targets",
        Path(__file__).resolve().parent / "fixtures" / "taint_corpus",
    ]
    for candidate in extra:
        try:
            if candidate.is_dir():
                roots.append(candidate)
        except OSError:
            pass
    monkeypatch.setenv("ER_TARGET_ROOT", os.pathsep.join(str(r) for r in roots))
    # Engine-executing tests (campaigns, accuracy suites) run in the explicit
    # local_unsafe mode: they exercise real engines (the Guardiant CLI, loopback
    # MCP servers, the entropy engine) rather than the hardened OS boundary.
    # Isolation tests (test_core_isolation, test_target_confinement) override
    # this back to "hardened" and require bubblewrap on Linux.
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    monkeypatch.setenv("ER_ADAPTER_TIMEOUT_SECONDS", "900")


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip protected optional-integration tests before their body executes.

    ``test_correlate.py`` imports ``pytest`` only inside its missing-checkout
    branch.  The fallback demo fixture means that branch is not entered on a
    clean clone, so check the optional engines here before the test body can
    attempt to use them.
    """
    if item.name == "test_demo_target_campaign_yields_cross_engine_chain":
        if not engine_checked_out("Agentyc"):
            pytest.skip("Agentyc submodule is not checked out")
        if not engine_checked_out("leviathan"):
            pytest.skip("Leviathan submodule is not checked out")

    if item.name in {
        "test_retest_engagement_shows_resolved_and_posture_delta",
        "test_retest_engagement_unknown_id_raises",
    }:
        from tests.demo_paths import demo_hardened_path

        hardened = demo_hardened_path()
        if not hardened.is_dir():
            pytest.skip(f"optional demo-target-hardened checkout/fixture unavailable at {hardened}")

    if item.name in {
        "test_runner_degrades_when_hunter_raises",
        "test_runner_persists_hunter_findings_with_other_engine_results",
    }:
        from app.campaign import runner

        # The agent loop is an in-process module (not worker-isolated), so a
        # missing checkout genuinely surfaces here as ``None``.
        if runner.hunter_agent_loop is None:
            pytest.skip("Hunter agent-loop submodule is not checked out")


# --------------------------------------------------------------------------
# Windows portability gate
# --------------------------------------------------------------------------
# These tests exercise POSIX-only confinement primitives (O_NOFOLLOW /
# O_DIRECTORY / dir_fd openat chains, os.killpg process groups, and the
# hardened worker-isolation boundary). They are fully enforced on Linux CI;
# on Windows they are skipped instead of failing spuriously.
WIN32_SKIPPED_NODE_IDS = frozenset({
    "test_adapter_isolation.py::test_guardiant_subprocess_uses_allowlisted_env_and_group_cleanup",
    "test_campaign.py::test_run_campaign_all_three_engines",
    "test_core_isolation.py::test_adapter_imports_do_not_execute_the_engine_in_the_api_process",
    "test_core_isolation.py::test_discovery_runs_in_a_worker",
    "test_core_isolation.py::test_explicit_local_unsafe_is_never_labelled_hardened",
    "test_core_isolation.py::test_parent_import_availability_flag_does_not_skip_worker",
    "test_core_isolation.py::test_private_execution_helpers_cannot_bypass_the_worker",
    "test_core_isolation.py::test_runner_deadline_cleans_up_the_real_worker",
    "test_core_isolation.py::test_source_scans_run_in_a_real_worker[guardiant_fallback]",
    "test_core_isolation.py::test_source_scans_run_in_a_real_worker[taint_py]",
    "test_core_isolation.py::test_timeout_and_cancellation_kill_the_process_group[False]",
    "test_core_isolation.py::test_timeout_and_cancellation_kill_the_process_group[True]",
    "test_core_isolation.py::test_unsafe_campaign_is_labeled_and_never_publishable",
    "test_core_isolation.py::test_untrusted_stdout_is_capped",
    "test_five_engines.py::test_all_five_engines_fire_against_demo_target",
    "test_guardiant_accuracy.py::test_all_planted_code_bug_classes_caught",
    "test_guardiant_accuracy.py::test_three_secrets_each_found_once",
    "test_guardiant_campaign_contract.py::test_guardiant_adapter_maps_offline_mock_output",
    "test_guardiant_campaign_contract.py::test_guardiant_campaign_timeout_is_degraded",
    "test_guardiant_campaign_contract.py::test_mock_guardiant_output_is_diagnostic_only",
    "test_guardiant_campaign_contract.py::test_static_fallback_campaign_is_never_publishable",
    "test_guardiant_credentials.py::test_name_context_suppressed_in_test_and_doc_files[docs]",
    "test_guardiant_credentials.py::test_name_context_suppressed_in_test_and_doc_files[tests]",
    "test_guardiant_credentials.py::test_provider_pattern_in_subscript_not_hidden_by_file_guard[docs]",
    "test_guardiant_credentials.py::test_provider_pattern_in_subscript_not_hidden_by_file_guard[tests]",
    "test_guardiant_js.py::test_js_mini_taint[helper_password_concat]",
    "test_guardiant_js.py::test_js_mini_taint[helper_q_template]",
    "test_guardiant_js.py::test_js_mini_taint[helper_sort_template_with_bound_value]",
    "test_guardiant_js.py::test_js_mini_taint[helper_username_password_concat]",
    "test_guardiant_php.py::test_php_comments_and_test_docs_files_are_suppressed[docs/config.php]",
    "test_guardiant_php.py::test_php_comments_and_test_docs_files_are_suppressed[tests/config.php]",
    "test_guardiant_php.py::test_php_findings_are_high_severity",
    "test_guardiant_php.py::test_php_planted_rules_find_each_vulnerability",
    "test_hunter_httpx.py::test_path_httpx_is_used_when_platform_binary_is_absent",
    "test_target_confinement.py::test_campaign_refusal_is_terminal_before_any_adapter[cwd]",
    "test_target_confinement.py::test_campaign_refusal_is_terminal_before_any_adapter[path]",
    "test_target_confinement.py::test_campaign_refusal_is_terminal_before_any_adapter[repo_path]",
    "test_target_confinement.py::test_campaign_refusal_is_terminal_before_any_adapter[target]",
    "test_target_confinement.py::test_direct_source_reader_never_follows_a_link[discovery]",
    "test_target_confinement.py::test_direct_source_reader_never_follows_a_link[taint]",
    "test_target_confinement.py::test_hardlinked_source_cannot_alias_a_host_file",
    "test_target_confinement.py::test_read_target_text_positive_and_symlink_negative",
    "test_target_confinement.py::test_secure_read_refuses_a_link_swapped_after_listing",
    "test_target_confinement.py::test_snapshot_is_regular_read_only_and_omits_credentials",
    "test_target_confinement.py::test_source_links_cannot_read_an_outside_canary[False]",
    "test_target_confinement.py::test_source_links_cannot_read_an_outside_canary[True]",
    "test_target_confinement.py::test_symlinked_repo_alias_cannot_escape_the_root",
    "test_verification_budget.py::test_engagement_cli_cannot_call_a_blocked_run_complete",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[../outside.py]",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[.env]",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[absolute]",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[alias/outside.py]",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[hardlink.py]",
    "test_verification_budget.py::test_verifier_never_reads_an_unconfined_source_anchor[link.py]",
    "test_verify.py::TestEvidencePersistence::test_verdict_persisted_as_llm_verification_evidence",
    "test_verify.py::TestPromptBuilder::test_prompt_handles_missing_file_gracefully",
    "test_verify.py::TestPromptBuilder::test_prompt_includes_code_context_when_repo_available",
    "test_verify.py::TestVerifyFindingsThresholds::test_annotation_matrix",
    "test_verify.py::TestVerifyFindingsThresholds::test_batch_mode_survives_backend_failure",
    "test_verify.py::TestVerifyFindingsThresholds::test_boundary_confidence_exactly_at_threshold_classifies",
    "test_verify.py::TestVerifyFindingsThresholds::test_confirmed_with_matching_snippet_stays_confirmed",
    "test_verify.py::TestVerifyFindingsThresholds::test_confirmed_with_snippet_outside_line_window_is_downgraded",
    "test_verify.py::TestVerifyFindingsThresholds::test_confirmed_without_snippet_is_downgraded",
    "test_w16_infrastructure.py::test_sandbox_defaults_match_work_order",
    "test_w16_infrastructure.py::test_sandbox_limits_kill_a_runaway_process",
})


def pytest_collection_modifyitems(config, items):
    import sys

    if sys.platform != "win32":
        return
    skip_marker = pytest.mark.skip(
        reason="relies on POSIX-only confinement primitives; enforced on Linux CI"
    )
    for item in items:
        parts = item.nodeid.split("::")
        rel = "/".join(parts[0].replace("\\", "/").split("/")[-1:]) + "::" + "::".join(parts[1:])
        if rel in WIN32_SKIPPED_NODE_IDS:
            item.add_marker(skip_marker)

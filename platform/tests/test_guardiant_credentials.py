"""R4-A credential-assignment regressions; all embedded credentials are synthetic.

Exercise the fallback's actual findings as well as its placeholder/entropy
boundary. Optional local corpus data is used only for the negative replay.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from app.adapters import guardiant_fallback
from app.schema.models import Severity


@pytest.mark.parametrize(
    "source",
    [
        "app.config['SECRET_KEY'] = 'very_vulnerable_secret_key'",
        'settings["API_TOKEN"] = "r4-B7m9Q2z8N5p3"',
        "cfg.PASSWORD = 'r4-B7m9Q2z8N5p3'",
        "settings [ 'JWT_SECRET_KEY' ] = 'r4-B7m9Q2z8N5p3'",
        'settings["DB_PASSWORD"] = "r4-B7m9Q2z8N5p3"',
        "app.config['SECRET_KEY'] = 'development_key'  # local configuration",
        "SECRET_KEY = 'very_vulnerable_secret_key'",
        "api_key = 'r4-B7m9Q2z8N5p3'",
    ],
    ids=[
        "flask-secret", "subscript-token", "attribute-password",
        "prefixed-subscript", "subscript-password", "key-suffix",
        "bare-key-suffix", "existing-bare-assignment",
    ],
)
def test_literal_secret_assignment_yields_one_finding(tmp_path: Path, source: str) -> None:
    (tmp_path / "configuration.py").write_text(source + "\n", encoding="utf-8")
    findings = asyncio.run(guardiant_fallback.scan({"repo_path": str(tmp_path)}))

    assert len(findings) == 1
    finding = findings[0]
    assert finding.context["category"] == "hardcoded_secret"
    assert finding.engine_finding_id == "VCVF-SEC-001"
    assert finding.severity == Severity.HIGH
    assert finding.affected == ["configuration.py:1"]
    assert finding.evidence_kind == "static_analysis"


@pytest.mark.parametrize("target", ["app.config['SECRET_KEY']", 'settings["API_TOKEN"]', "cfg.PASSWORD"])
@pytest.mark.parametrize(
    "value",
    [
        "sk-xxx", "YourApiKey", "YourLongServiceApiKey", "your_api_key_here",
        "your-key-here", "my-secret-key", "explicit-key", "placeholder-value", "OPENAI_API_KEY",
        "sk-xxx1234567890abcdefghijklmnop", "sk-test1234567890abcdefghijklmnop",
        "<INSERT_CREDENTIAL_HERE>", "${SERVICE_CREDENTIAL}", "{{SERVICE_CREDENTIAL}}",
    ],
)
def test_placeholders_remain_suppressed(target: str, value: str) -> None:
    assert guardiant_fallback._match_secret(f"{target} = '{value}'") is None


@pytest.mark.parametrize("target", ["app.config['SECRET_KEY']", 'settings["API_TOKEN"]', "cfg.PASSWORD"])
@pytest.mark.parametrize(
    "rhs",
    [
        "os.environ['SERVICE_CREDENTIAL']",
        "os.getenv('GOOGLE_API_KEY', 'your-key-here')",
        "load_credential()", "runtime_credential", "None", "os.urandom(24)",
        'f"{runtime_credential}"',
    ],
)
def test_nonliteral_assignments_remain_suppressed(target: str, rhs: str) -> None:
    assert guardiant_fallback._match_secret(f"{target} = {rhs}") is None


@pytest.mark.parametrize("target", ["app.config['SECRET_KEY']", "cfg.PASSWORD"])
@pytest.mark.parametrize("value", ["dvga", "aaaaaaaaaaaaaaaaaaaa", "amber_amber_amber"])
def test_length_and_entropy_guards_remain_in_force(target: str, value: str) -> None:
    # The last value is long enough and has 2.57 bits/char: lowering to 2.4
    # would accept it. R4's concrete core case already exceeds 3.0 bits/char.
    assert guardiant_fallback._match_secret(f"{target} = '{value}'") is None


@pytest.mark.parametrize(
    "source",
    [
        "# app.config['SECRET_KEY'] = 'r4-B7m9Q2z8N5p3'",
        "// settings['API_TOKEN'] = 'r4-B7m9Q2z8N5p3'",
        "settings['PUBLIC_API_KEY'] = 'r4-B7m9Q2z8N5p3'",
        "settings['TEST_API_KEY'] = 'r4-B7m9Q2z8N5p3'",
        "settings['EXAMPLE_SECRET_KEY'] = 'r4-B7m9Q2z8N5p3'",
        "settings['DISPLAY_LABEL'] = 'r4-B7m9Q2z8N5p3'",
        "settings[credential_name] = 'r4-B7m9Q2z8N5p3'",
        "app.config['SECRET_KEY'] == 'r4-B7m9Q2z8N5p3'",
    ],
)
def test_safe_contexts_remain_suppressed(source: str) -> None:
    assert guardiant_fallback._match_secret(source) is None


@pytest.mark.parametrize("directory", ["tests", "docs"])
def test_name_context_suppressed_in_test_and_doc_files(tmp_path: Path, directory: str) -> None:
    path = tmp_path / directory / "configuration.py"
    path.parent.mkdir()
    path.write_text("app.config['SECRET_KEY'] = 'very_vulnerable_secret_key'\n", encoding="utf-8")
    assert asyncio.run(guardiant_fallback.scan({"repo_path": str(tmp_path)})) == []


def test_provider_pattern_still_fires_without_secret_name() -> None:
    hit = guardiant_fallback._match_secret(
        "value = 'ghp_0123456789abcdefghijklmnopqrstuvwxyzAB'", allow_name_context=False,
    )
    assert hit is not None
    assert hit[2] == "VCVF-SEC-004"


@pytest.mark.parametrize("directory", ["tests", "docs"])
def test_provider_pattern_in_subscript_not_hidden_by_file_guard(tmp_path: Path, directory: str) -> None:
    path = tmp_path / directory / "configuration.py"
    path.parent.mkdir()
    path.write_text(
        "settings['API_TOKEN'] = 'ghp_0123456789abcdefghijklmnopqrstuvwxyzAB'\n", encoding="utf-8",
    )
    findings = asyncio.run(guardiant_fallback.scan({"repo_path": str(tmp_path)}))
    assert len(findings) == 1
    assert findings[0].engine_finding_id == "VCVF-SEC-004"


def test_verified_secret_corpus_negatives_remain_suppressed() -> None:
    root = Path(__file__).resolve().parents[2] / "external-validation"
    verdict_path = root / "results" / "burst-verdicts.json"
    pool_path = root / "results" / "burst-pool.json"
    if not verdict_path.is_file() or not pool_path.is_file() or not (root / "targets").is_dir():
        pytest.skip("external-validation corpus and target clones are not installed")

    verdicts = json.loads(verdict_path.read_text(encoding="utf-8"))
    meta = json.loads(pool_path.read_text(encoding="utf-8"))["meta"]
    locations: dict[tuple[str, str], list[int]] = {}
    for record in verdicts:
        verdict = record.get("verdict") or {}
        if not isinstance(verdict, dict) or verdict.get("verdict") != "false_positive":
            continue
        item = meta.get(record.get("id"), {})
        if not any(word in item.get("title", "") for word in ("Secret", "Token", "Key", "Database URL")):
            continue
        path, _, line = item.get("location", "").rpartition(":")
        if line.isdigit():
            locations.setdefault((item["target"], path), []).append(int(line))

    checked = 0
    misfires = []
    for (target, path), lines in locations.items():
        repo = root / "targets" / target
        assert (repo / path).is_file(), f"Missing corpus source: {target}/{path}"
        findings = guardiant_fallback._scan_file(repo / path, repo)
        secret_locations = {
            location for finding in findings
            if finding.context.get("category") == "hardcoded_secret"
            for location in finding.affected
        }
        checked += len(lines)
        misfires.extend(f"{target}/{path}:{line}" for line in lines if f"{path}:{line}" in secret_locations)

    assert checked >= 50, f"Secret corpus unexpectedly shrank: {checked}"
    suppression = 1 - len(misfires) / checked
    print(f"\n[secret-corpus] checked={checked} suppressed={checked - len(misfires)} "
          f"suppression={suppression:.2%} misfires={len(misfires)}")
    assert suppression >= 0.985, misfires

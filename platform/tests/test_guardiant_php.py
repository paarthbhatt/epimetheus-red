"""Accuracy fixtures for the calibrated PHP fallback rules."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.adapters import guardiant_fallback
from app.schema.models import Severity


PLANTED_PHP: dict[str, str] = {
    "vulnerable.php": (
        "<?php\n"
        "$result = shell_exec('ping ' . $_GET['ip']);\n"
        "$result = mysqli_query($db, \"SELECT * FROM users WHERE id = '$id'\");\n"
        "include($_GET['page']);\n"
    ),
    "config.inc.php": "$config['db_password'] = \"hardcoded\";\n",
}

SAFE_PHP: dict[str, str] = {
    "prepared.php": (
        "<?php\n"
        "$stmt = $mysqli->prepare('SELECT * FROM users WHERE id = ?');\n"
        "$stmt->bind_param('i', $id);\n"
        "$stmt->execute();\n"
    ),
    "escaped.php": (
        "<?php\n"
        "$result = shell_exec('ping ' . escapeshellarg($_GET['ip']));\n"
    ),
    "constant.php": "<?php\ninclude __DIR__ . '/constant-page.php';\n",
    "config.php": "$config['db_password'] = getenv('DB_PASSWORD');\n",
}


@pytest.fixture
def php_fixture_repo(tmp_path: Path) -> Path:
    planted_dir = tmp_path / "planted"
    safe_dir = tmp_path / "safe"
    planted_dir.mkdir()
    safe_dir.mkdir()
    for name, source in PLANTED_PHP.items():
        (planted_dir / name).write_text(source, encoding="utf-8")
    for name, source in SAFE_PHP.items():
        (safe_dir / name).write_text(source, encoding="utf-8")
    return tmp_path


def _scan(repo: Path):
    return asyncio.run(guardiant_fallback.scan({"repo_path": str(repo)}))


def _write_php(repo: Path, relative_path: str, source: str) -> None:
    path = repo / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def _path_line(finding) -> tuple[str, int]:
    path, line = finding.affected[0].rsplit(":", 1)
    return path, int(line)


def test_php_planted_rules_find_each_vulnerability(php_fixture_repo: Path) -> None:
    findings = _scan(php_fixture_repo)
    observed = set()
    for finding in findings:
        path, line = _path_line(finding)
        if path.startswith("planted/"):
            observed.add(((finding.context or {}).get("category", ""), path, line))

    assert {
        ("command_injection", "planted/vulnerable.php", 2),
        ("sql_injection", "planted/vulnerable.php", 3),
        ("path_traversal", "planted/vulnerable.php", 4),
        ("hardcoded_secret", "planted/config.inc.php", 1),
    } <= observed


def test_php_findings_are_high_severity(php_fixture_repo: Path) -> None:
    findings = _scan(php_fixture_repo)
    php_findings = [
        finding for finding in findings
        if _path_line(finding)[0].startswith("planted/")
    ]
    assert php_findings
    assert all(finding.severity == Severity.HIGH for finding in php_findings)


def test_php_safe_lookalikes_are_suppressed(php_fixture_repo: Path) -> None:
    findings = _scan(php_fixture_repo)
    safe_findings = [
        finding for finding in findings
        if _path_line(finding)[0].startswith("safe/")
    ]
    assert safe_findings == []


@pytest.mark.parametrize(
    ("case", "source"),
    [
        (
            "constant_assignment_then_query",
            """<?php
$sql = "SELECT * FROM users WHERE id = 1";
mysqli_query($db, $sql);
""",
        ),
        (
            "single_quoted_sql_literal",
            r"""<?php
$result = mysqli_query($db, 'SELECT * FROM users WHERE id = \'$id\'');
""",
        ),
        (
            "assignment_then_prepare_bind",
            """<?php
$sql = "SELECT * FROM users WHERE id = ?";
$stmt = $mysqli->prepare($sql);
$stmt->bind_param('i', $id);
""",
        ),
        (
            "procedural_prepare",
            """<?php
$stmt = mysqli_prepare($db, "SELECT * FROM users WHERE id = ?");
mysqli_stmt_bind_param($stmt, "i", $id);
""",
        ),
    ],
)
def test_php_safe_sql_shapes_are_suppressed(
    tmp_path: Path, case: str, source: str,
) -> None:
    _write_php(tmp_path, f"{case}.php", source)

    findings = [
        finding for finding in _scan(tmp_path)
        if (finding.context or {}).get("category") == "sql_injection"
    ]

    assert findings == []


@pytest.mark.parametrize("relative_path", ["tests/config.php", "docs/config.php"])
def test_php_comments_and_test_docs_files_are_suppressed(
    tmp_path: Path, relative_path: str,
) -> None:
    _write_php(
        tmp_path,
        relative_path,
        """<?php
// $config['db_password'] = 'TrulyRandomSyntheticSecret123!';
$config['db_password'] = 'TrulyRandomSyntheticSecret123!';
""",
    )

    assert _scan(tmp_path) == []


def test_php_config_dist_getenv_fallback_finds_hardcoded_default(tmp_path: Path) -> None:
    _write_php(
        tmp_path,
        "config.inc.php.dist",
        "<?php\n$config['db_password'] = getenv('DB_PASSWORD') ?: 'hardcoded';\n",
    )

    findings = _scan(tmp_path)

    assert [
        (finding.context or {}).get("category") for finding in findings
    ] == ["hardcoded_secret"]
    assert findings[0].affected == ["config.inc.php.dist:2"]


def test_php_provider_shaped_secret_is_reported_once(tmp_path: Path) -> None:
    synthetic_provider_token = "sk-SYNTHETIC_ONLY_1234567890ABCD"
    _write_php(
        tmp_path,
        "config.inc.php.dist",
        "<?php\n"
        f"$config['api_key'] = '{synthetic_provider_token}';\n",
    )

    findings = _scan(tmp_path)

    assert len(findings) == 1
    assert (findings[0].context or {}).get("category") == "hardcoded_secret"
    assert findings[0].affected == ["config.inc.php.dist:2"]


@pytest.mark.parametrize("sink", ["shell_exec", "system", "exec", "passthru", "popen"])
def test_php_command_sinks_require_unescaped_dynamic_input(
    tmp_path: Path, sink: str,
) -> None:
    _write_php(tmp_path, f"unsafe_{sink}.php", f"<?php\n$result = {sink}($_GET['value']);\n")
    _write_php(
        tmp_path,
        f"safe_{sink}.php",
        f"<?php\n$result = {sink}(escapeshellarg($_GET['value']));\n",
    )

    findings = _scan(tmp_path)
    unsafe_findings = [
        finding for finding in findings
        if _path_line(finding)[0] == f"unsafe_{sink}.php"
    ]
    safe_findings = [
        finding for finding in findings
        if _path_line(finding)[0] == f"safe_{sink}.php"
    ]

    assert [(finding.context or {}).get("category") for finding in unsafe_findings] == [
        "command_injection"
    ]
    assert safe_findings == []


@pytest.mark.parametrize("include_fn", ["include", "include_once", "require", "require_once"])
def test_php_include_variants_distinguish_request_concat_from_constant_path(
    tmp_path: Path, include_fn: str,
) -> None:
    _write_php(
        tmp_path,
        f"unsafe_{include_fn}.php",
        f"<?php\n{include_fn}(__DIR__ . '/' . $_GET['page']);\n",
    )
    _write_php(
        tmp_path,
        f"safe_{include_fn}.php",
        f"<?php\n{include_fn} __DIR__ . '/page.php';\n",
    )

    findings = _scan(tmp_path)
    unsafe_findings = [
        finding for finding in findings
        if _path_line(finding)[0] == f"unsafe_{include_fn}.php"
    ]
    safe_findings = [
        finding for finding in findings
        if _path_line(finding)[0] == f"safe_{include_fn}.php"
    ]

    assert [(finding.context or {}).get("category") for finding in unsafe_findings] == [
        "path_traversal"
    ]
    assert safe_findings == []


def test_php_mixed_safe_and_unsafe_sql_reports_only_unsafe_assignment(tmp_path: Path) -> None:
    _write_php(
        tmp_path,
        "mixed.php",
        """<?php
$safe_sql = "SELECT * FROM users WHERE id = 1";
mysqli_query($db, $safe_sql);
$unsafe_sql = "SELECT * FROM users WHERE id = '$id'";
mysqli_query($db, $unsafe_sql);
""",
    )

    findings = [
        finding for finding in _scan(tmp_path)
        if (finding.context or {}).get("category") == "sql_injection"
    ]

    assert len(findings) == 1
    assert findings[0].affected == ["mixed.php:4"]

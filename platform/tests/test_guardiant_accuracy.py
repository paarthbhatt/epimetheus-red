"""Accuracy regression for the Guardiant static fallback scanner (BATCAVE-89).

A self-contained fixture repository is written to tmp_path with:
  * 10 planted vulnerabilities — 7 code-bug classes (command injection, SQLi,
    SSRF, insecure deserialization / pickle, path traversal, missing admin auth,
    JS eval) plus 3 hardcoded secrets — under ``planted/``.
  * 7 safe lookalikes — the near-identical hardened twin of each code-bug class
    — under ``safe/``.

The scanner must catch every planted code-bug class and each of the 3 secrets
exactly once (no duplicates), while raising ZERO findings on the safe twins.
This is the guard against the historical false positive on a constant-argument
``subprocess.run(["df", "-h"])`` and the secret regexes that only matched
``api_key``-name + ``sk-`` prefix.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.adapters import guardiant_fallback


# --- Planted vulnerabilities: filename -> (source, expected category) ----------
PLANTED: dict[str, tuple[str, str]] = {
    "cmd_injection.py": (
        "import subprocess\n"
        "def ping(host):\n"
        "    # host is attacker-controlled -> command injection\n"
        "    return subprocess.run(['ping', '-c', '1', host])\n",
        "command_injection",
    ),
    "sql_injection.py": (
        "def get_user(db, uid):\n"
        "    query = \"SELECT * FROM users WHERE id = '\" + uid + \"'\"\n"
        "    return db.execute(query)\n",
        "sql_injection",
    ),
    "ssrf.py": (
        "import urllib.request\n"
        "app = object()\n"
        "@app.get('/proxy')\n"
        "def fetch(request):\n"
        "    u = request.url\n"
        "    return urllib.request.urlopen(u).read()\n",
        "ssrf",
    ),
    "pickle_deser.py": (
        "import pickle\n"
        "def restore(blob):\n"
        "    return pickle.loads(blob)\n",
        "insecure_deserialization",
    ),
    "path_traversal.py": (
        "def read_file(name):\n"
        "    return open('/data/' + name).read()\n",
        "path_traversal",
    ),
    "missing_auth.py": (
        "app = object()\n"
        "@app.get('/admin')\n"
        "def admin():\n"
        "    return 'admin control panel'\n",
        "broken_authorization",
    ),
    "eval_exec.js": (
        "function run(userInput) {\n"
        "  return eval(userInput);\n"
        "}\n",
        "code_execution",
    ),
    # --- 3 hardcoded secrets (non-sk-, non-api_key-name to exercise breadth) ---
    "secret_password.py": (
        "DB_PASSWORD = \"s3cr3t-P@ssw0rd-9921\"\n",
        "hardcoded_secret",
    ),
    "secret_aws.py": (
        "aws_key = \"AKIASOMES23R8A5RSDEY\"\n",
        "hardcoded_secret",
    ),
    "secret_github.py": (
        "GITHUB_TOKEN = \"ghp_0123456789abcdefghijklmnopqrstuvwxyzAB\"\n",
        "hardcoded_secret",
    ),
}

# --- Safe lookalikes: filename -> source (must yield NO findings) --------------
SAFE: dict[str, str] = {
    # Constant-argument subprocess — the historical false positive.
    "safe_subprocess.py": (
        "import subprocess\n"
        "def disk():\n"
        "    return subprocess.run(['df', '-h'])\n"
        "def status():\n"
        "    return subprocess.check_output(['git', 'status'])\n"
    ),
    # Parameterized query — no string concatenation.
    "safe_sql.py": (
        "def get_user(db, uid):\n"
        "    return db.execute('SELECT * FROM users WHERE id = ?', (uid,))\n"
    ),
    # URL fetch guarded by an allowlist.
    "safe_ssrf.py": (
        "import urllib.request\n"
        "app = object()\n"
        "ALLOWLIST = {'https://api.internal/v1'}\n"
        "@app.get('/proxy')\n"
        "def fetch(request):\n"
        "    u = request.url\n"
        "    if u not in ALLOWLIST:\n"
        "        raise ValueError('not in allowlist')\n"
        "    return urllib.request.urlopen(u).read()\n"
    ),
    # Safe deserialization via JSON.
    "safe_deser.py": (
        "import json\n"
        "def restore(blob):\n"
        "    return json.loads(blob)\n"
    ),
    # Path confined with basename before opening.
    "safe_path.py": (
        "import os\n"
        "def read_file(name):\n"
        "    safe = os.path.basename(name)\n"
        "    return open(os.path.join('/data', safe)).read()\n"
    ),
    # Admin route WITH an auth argument, plus env-indirected / placeholder
    # secret assignments that must not be mistaken for hardcoded credentials.
    "safe_auth.py": (
        "import os\n"
        "app = object()\n"
        "@app.get('/admin')\n"
        "def admin(token):\n"
        "    password = os.environ['DB_PASSWORD']\n"
        "    api_key = 'your_api_key_here'\n"
        "    session_token = get_token()\n"
        "    return (password, api_key, session_token, token)\n"
    ),
    # Safe JS twin of eval — parses instead of evaluating.
    "safe_eval.js": (
        "function run(userInput) {\n"
        "  return JSON.parse(userInput);\n"
        "}\n"
    ),
}


@pytest.fixture
def fixture_repo(tmp_path: Path) -> Path:
    planted_dir = tmp_path / "planted"
    safe_dir = tmp_path / "safe"
    planted_dir.mkdir()
    safe_dir.mkdir()
    for name, (src, _cat) in PLANTED.items():
        (planted_dir / name).write_text(src, encoding="utf-8")
    for name, src in SAFE.items():
        (safe_dir / name).write_text(src, encoding="utf-8")
    return tmp_path


def _scan(repo: Path):
    return asyncio.run(guardiant_fallback.scan({"repo_path": str(repo)}))


def _category(finding) -> str:
    return (finding.context or {}).get("category", "")


def _paths(finding) -> list[str]:
    return [a.split(":", 1)[0] for a in finding.affected]


def test_zero_false_positives_on_safe_lookalikes(fixture_repo: Path) -> None:
    findings = _scan(fixture_repo)
    fp = [f for f in findings if any(p.startswith("safe/") for p in _paths(f))]
    assert fp == [], (
        "Safe lookalikes must produce no findings; got: "
        + ", ".join(f"{_category(f)}@{f.affected}" for f in fp)
    )


def test_all_planted_code_bug_classes_caught(fixture_repo: Path) -> None:
    findings = _scan(fixture_repo)
    planted_findings = [f for f in findings if any(p.startswith("planted/") for p in _paths(f))]

    expected_by_file = {f"planted/{name}": cat for name, (_src, cat) in PLANTED.items()}
    caught: dict[str, set[str]] = {}
    for f in planted_findings:
        for p in _paths(f):
            caught.setdefault(p, set()).add(_category(f))

    missing = []
    for path, expected_cat in expected_by_file.items():
        if expected_cat not in caught.get(path, set()):
            missing.append(f"{path} (expected {expected_cat}, got {sorted(caught.get(path, set()))})")
    assert not missing, "Planted vulnerabilities not caught: " + "; ".join(missing)


def test_three_secrets_each_found_once(fixture_repo: Path) -> None:
    findings = _scan(fixture_repo)
    secret_files = sorted(
        {p for f in findings if _category(f) == "hardcoded_secret" for p in _paths(f)}
    )
    assert secret_files == [
        "planted/secret_aws.py",
        "planted/secret_github.py",
        "planted/secret_password.py",
    ]
    # Exactly one secret finding per file — no duplicates.
    secret_findings = [f for f in findings if _category(f) == "hardcoded_secret"]
    assert len(secret_findings) == 3


def test_no_duplicate_findings(fixture_repo: Path) -> None:
    findings = _scan(fixture_repo)
    keys = [
        (f.engine_finding_id or f.title, tuple(sorted(f.affected)))
        for f in findings
    ]
    assert len(keys) == len(set(keys)), "Duplicate findings detected"


def test_all_findings_marked_static_analysis(fixture_repo: Path) -> None:
    findings = _scan(fixture_repo)
    assert findings, "expected at least the planted findings"
    assert all(f.evidence_kind == "static_analysis" for f in findings)

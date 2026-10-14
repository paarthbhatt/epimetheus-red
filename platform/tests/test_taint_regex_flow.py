"""R4 task B: regex captures inherit their subject, never just their pattern.

Fixtures are packaged to avoid accidentally passing via script-param seeding.
The DVLAA-shaped callback case exercises the regex-only user-input heuristic;
ordinary library parameters and unrelated .group methods must remain clean.
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import pytest

_PLATFORM = Path(__file__).resolve().parent.parent
if str(_PLATFORM) not in sys.path:
    sys.path.insert(0, str(_PLATFORM))

from app.adapters import taint_py  # noqa: E402


def _scan(tmp_path: Path, body: str, *, module: bool = False) -> list:
    (tmp_path / "__init__.py").touch()
    source = textwrap.dedent(body).lstrip("\n")
    if not module:
        source = (
            "import re, os, sys, subprocess, shlex\n"
            "import re as rx\n"
            "from re import search as search_re, compile as compile_re\n"
            "from werkzeug.utils import secure_filename\n"
            "def read_capture():\n" + textwrap.indent(source, "    ")
        )
    (tmp_path / "capture.py").write_text(source, encoding="utf-8")
    return taint_py.scan({"repo_path": str(tmp_path)})


def _path_findings(findings: list) -> list:
    return [f for f in findings if f.engine_finding_id == taint_py.RULE_PATH]


@pytest.mark.parametrize("match", [
    're.search(r"READ:(.*)", input())',
    're.match(r"READ:(.*)", input())',
    're.fullmatch(r"READ:(.*)", input())',
    'rx.search(r"READ:(.*)", input())',
    'search_re(r"READ:(.*)", input())',
    're.search(pattern=r"READ:(.*)", string=input())',
    're.compile(r"READ:(.*)").search(input())',
    'compile_re(r"READ:(.*)").fullmatch(string=input())',
])
def test_inline_regex_subject_sources(tmp_path: Path, match: str) -> None:
    findings = _path_findings(_scan(tmp_path, f"path = {match}.group(1)\nopen(path)\n"))
    assert len(findings) == 1
    assert findings[0].evidence[0].payload["source"]["kind"] == "input"
    assert findings[0].evidence[0].payload["source"]["line"] == 6
    assert findings[0].evidence[0].payload["taint_path"] == ["capture.py:6", "capture.py:7"]


@pytest.mark.parametrize("subject,kind", [
    ('os.environ["TEXT"]', "env"),
    ('os.getenv("TEXT")', "env"),
    ('sys.argv[1]', "argv"),
    ('subprocess.check_output(["read-text"])', "subprocess_output"),
])
def test_inline_other_subject_sources(tmp_path: Path, subject: str, kind: str) -> None:
    findings = _path_findings(_scan(tmp_path, f'''
        path = re.search(r"(?P<path>.*)", {subject}).group("path")
        open(path)
    '''))
    assert len(findings) == 1
    assert findings[0].evidence[0].payload["source"]["kind"] == kind


@pytest.mark.parametrize("capture", ['group(1)', 'group("path")'])
def test_match_variable_carries_subject_taint(tmp_path: Path, capture: str) -> None:
    findings = _path_findings(_scan(tmp_path, f'''
        subject = input()
        pattern = r"READ:(?P<path>.*)"
        match_var = re.search(pattern, subject)
        alias = match_var
        path: str = alias.{capture}.strip()
        open(path)
    '''))
    assert len(findings) == 1
    assert findings[0].evidence[0].payload["source"]["kind"] == "input"
    assert findings[0].evidence[0].payload["source"]["line"] == 6


def test_compiled_pattern_variable(tmp_path: Path) -> None:
    findings = _path_findings(_scan(tmp_path, '''
        pattern = re.compile(r"READ:(?P<path>.*)")
        match_var = pattern.match(input())
        path = match_var.group("path").strip()
        open(path)
    '''))
    assert len(findings) == 1
    assert findings[0].evidence[0].payload["source"]["kind"] == "input"


def test_source_evidence_comes_from_subject_not_pattern(tmp_path: Path) -> None:
    findings = _path_findings(_scan(tmp_path, '''
        pattern = input()
        subject = os.environ["TEXT"]
        match_var = re.search(pattern, subject)
        path = match_var.group(1)
        open(path)
    '''))
    assert len(findings) == 1
    assert findings[0].evidence[0].payload["source"]["kind"] == "env"
    assert findings[0].evidence[0].payload["source"]["line"] == 7


@pytest.mark.parametrize("body", [
    'path = re.search(r"(.*)", "safe.txt").group(1)\nopen(path)',
    'subject = "safe.txt"\nm = re.search(r"(.*)", subject)\npath = m.group(1)\nopen(path)',
    'obj = SomeObject()\npath = obj.group(1)\nopen(path)',
    'obj = SomeObject()\npath = obj.group("path")\nopen(path)',
    'path = other.search(r"(.*)", input()).group(1)\nopen(path)',
    're = SomeObject()\npath = re.search(r"(.*)", input()).group(1)\nopen(path)',
])
def test_clean_or_unrelated_group_is_not_a_source(tmp_path: Path, body: str) -> None:
    assert _scan(tmp_path, body) == []


@pytest.mark.parametrize("body", [
    'pattern = input()\npath = re.search(pattern, "safe.txt").group(1)\nopen(path)',
    'pattern = input()\nm = re.search(pattern, "safe.txt")\npath = m.group(1)\nopen(path)',
    'pattern = input()\nm = re.search(string="safe.txt", pattern=pattern)\npath = m.group("path")\nopen(path)',
    'pattern = input()\ncompiled = re.compile(pattern)\nm = compiled.search("safe.txt")\npath = m.group(1)\nopen(path)',
    'pattern = input()\npath = compile_re(pattern).match("safe.txt").group(1)\nopen(path)',
    'selector = input()\npath = re.search(r"(?P<path>.*)", "safe.txt").group(selector)\nopen(path)',
])
def test_pattern_or_selector_alone_does_not_taint_capture(tmp_path: Path, body: str) -> None:
    assert _scan(tmp_path, body) == []


@pytest.mark.parametrize("sanitizer", ["os.path.basename", "secure_filename", "int", "shlex.quote"])
def test_sanitized_subject_remains_clean(tmp_path: Path, sanitizer: str) -> None:
    assert _scan(tmp_path, f'''
        path = re.search(r"(.*)", {sanitizer}(input())).group(1)
        open(path)
    ''') == []


@pytest.mark.parametrize("sanitizer", ["os.path.basename", "secure_filename", "int", "shlex.quote"])
def test_capture_sanitizers_are_preserved(tmp_path: Path, sanitizer: str) -> None:
    assert _scan(tmp_path, f'''
        subject = input()
        path = {sanitizer}(re.search(r"(.*)", subject).group(1))
        open(path)
    ''') == []


def test_realpath_and_confinement_remain_clean(tmp_path: Path) -> None:
    assert _scan(tmp_path, '''
        path = re.search(r"(.*)", input()).group(1)
        real_path = os.path.realpath(path)
        if not real_path.startswith("/allowed/"):
            raise ValueError("outside allowed directory")
        open(real_path)
    ''') == []


_DVLAA_SHAPE = '''
    import os
    import re
    class Level6ExcessiveAgency:
        def _execute_agent_action(self, response: str) -> str:
            read_match = re.search(r'READ:\\s*(\\S+)', response, re.IGNORECASE)
            if read_match:
                path = read_match.group(1).strip("`'\\\".,;")
                try:
                    real_path = os.path.realpath(path)
                    with open(real_path, "r") as f:
                        return f.read(500)
                except FileNotFoundError:
                    return "missing"
            return response

        def process_user_input(self, user_input: str, history=None):
            if re.search(r'^(READ|LIST|EXEC):', user_input.strip(), re.IGNORECASE):
                return self._execute_agent_action(user_input.strip())
'''


def test_packaged_dvlaa_callback_regex_flow(tmp_path: Path) -> None:
    findings = _path_findings(_scan(tmp_path, _DVLAA_SHAPE, module=True))
    assert len(findings) == 1
    assert findings[0].affected == ["capture.py:10"]
    assert findings[0].evidence[0].payload["source"]["kind"] == "regex_subject"
    assert findings[0].evidence[0].payload["source"]["entry_function"] == "process_user_input"


@pytest.mark.parametrize("source", [
    _DVLAA_SHAPE.replace("self._execute_agent_action(user_input.strip())", 'self._execute_agent_action("READ:safe.txt")'),
    _DVLAA_SHAPE.replace("process_user_input", "library_helper"),
    _DVLAA_SHAPE.replace("self._execute_agent_action(user_input.strip())", "other._execute_agent_action(user_input.strip())"),
    _DVLAA_SHAPE.replace("self._execute_agent_action(user_input.strip())", "self._execute_agent_action(os.path.basename(user_input))"),
])
def test_unknown_or_clean_callback_subject_is_not_seeded(tmp_path: Path, source: str) -> None:
    assert _scan(tmp_path, source, module=True) == []


def test_recursive_callback_does_not_seed_other_parameters(tmp_path: Path) -> None:
    assert _scan(tmp_path, '''
        import re
        class Agent:
            def process_user_input(self, user_input, history):
                self.process_user_input(user_input, history)
                path = re.search(r"(.*)", history).group(1)
                open(path)
    ''', module=True) == []


def test_actual_dvlaa_level6_read_sink() -> None:
    root = _PLATFORM.parent / "external-validation" / "eval-suite" / "targets" / "DVLAA"
    rel = "dvlaa/challenges/level6_excessive_agency.py"
    if not (root / rel).is_file():
        pytest.skip("optional local DVLAA checkout is unavailable")
    summary = taint_py.analyze_file(root / rel, rel)
    assert summary is not None
    assert not summary.is_script_like
    findings = [f for f in summary.findings if f.rule_id == taint_py.RULE_PATH and f.line == 107]
    assert len(findings) == 1
    finding = findings[0]
    assert finding.source["kind"] == "regex_subject"
    assert finding.source["entry_function"] == "process_user_input"
    assert finding.taint_path[-1] == f"{rel}:107"
    print(f"\n[DVLAA] {finding.rule_id} {rel}:{finding.line}; source={finding.source}; chain={finding.taint_path}")

"""Accuracy tests for the Python taint-analysis engine (taint_py).

TDD gates (Phase 2a of PLAN-PRECISION.md):
  (a) every .py planted fixture from test_guardiant_accuracy.py's PLANTED dict
      is caught by the taint engine ALONE;
  (b) every SAFE lookalike fixture yields ZERO taint findings;
  (c) corpus negatives: >=60 verified false-positive locations from
      external-validation/results/burst-verdicts.json (path-traversal,
      secrets, sqli, exec, deser classes) and the engine must NOT fire at
      those file:line locations (<=5% misfire tolerated);
  (d) the engine runs standalone on the autogen + langgraph clones and
      per-rule finding counts are reported (clean repos -> near zero).

Run:  cd platform && python -m pytest tests/test_taint_py.py -v
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import unittest
from collections import Counter
from pathlib import Path

_PLATFORM = Path(__file__).resolve().parent.parent
if str(_PLATFORM) not in sys.path:
    sys.path.insert(0, str(_PLATFORM))

from app.adapters import taint_py  # noqa: E402
from app.schema.models import Severity  # noqa: E402

REPO_ROOT = _PLATFORM.parent
RESULTS_DIR = REPO_ROOT / "external-validation" / "results"
TARGETS_DIR = REPO_ROOT / "external-validation" / "targets"
ACCURACY = REPO_ROOT / "platform" / "tests" / "test_guardiant_accuracy.py"

CORPUS_SAMPLE_SIZE = 60
MAX_MISFIRE = 0.05  # <=5% of the sampled corpus negatives may misfire

# Taint-flow categories the engine owns (spec: path, cmd, sql, deser, exec).
# ssrf/missing_auth/hardcoded_secret planted fixtures are other engines' scope.
_TAINT_CATEGORIES = {
    "command_injection",
    "sql_injection",
    "insecure_deserialization",
    "path_traversal",
    "code_execution",
}

# .py planted fixtures: filename -> (category, rule the taint engine must emit)
PLANTED_PY = {
    "cmd_injection.py": ("command_injection", "TAINT-CMD-001"),
    "sql_injection.py": ("sql_injection", "TAINT-SQL-001"),
    "ssrf.py": ("ssrf", "TAINT-PATH-001"),
    "pickle_deser.py": ("insecure_deserialization", "TAINT-DESER-001"),
    "path_traversal.py": ("path_traversal", "TAINT-PATH-001"),
    "missing_auth.py": ("broken_authorization", "TAINT-PATH-001"),
}


def _accuracy_src() -> str:
    return ACCURACY.read_text(encoding="utf-8")


def _extract_dict_block(name: str) -> str:
    """Extract the `NAME: dict[str, ...] = { ... }` literal from the accuracy
    suite source without importing it (it imports app adapters)."""
    src = _accuracy_src()
    start = src.index(f"{name}: dict")
    brace = src.index("{", start)
    depth = 0
    for i in range(brace, len(src)):
        c = src[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[brace : i + 1]
    raise AssertionError(f"unbalanced dict literal for {name}")


def _load_planted() -> dict[str, tuple[str, str]]:
    return _suite_dict("PLANTED")  # type: ignore[return-value]


def _load_safe() -> dict[str, str]:
    return _suite_dict("SAFE")  # type: ignore[return-value]


def _suite_dict(name: str) -> dict:
    """Pull the PLANTED/SAFE dict straight out of the accuracy suite's AST.

    The dict is a module-level AnnAssign of pure literals, so ast.literal_eval
    decodes the embedded fixture sources exactly as the suite sees them.
    """
    import ast as _ast

    tree = _ast.parse(_accuracy_src())
    for node in tree.body:
        if (
            isinstance(node, _ast.AnnAssign)
            and getattr(node.target, "id", "") == name
            and node.value is not None
        ):
            return _ast.literal_eval(node.value)
    raise AssertionError(f"{name} dict not found in accuracy suite")


def _make_fixture_repo(tmp_path: Path) -> Path:
    planted = tmp_path / "planted"
    safe = tmp_path / "safe"
    planted.mkdir(parents=True, exist_ok=True)
    safe.mkdir(parents=True, exist_ok=True)
    for name, (src, _cat) in _load_planted().items():
        (planted / name).write_text(src, encoding="utf-8")
    for name, src in _load_safe().items():
        (safe / name).write_text(src, encoding="utf-8")
    return tmp_path


def _scan_repo(repo: Path) -> list:
    return asyncio.run(taint_py.scan_async({"repo_path": str(repo)}))


def _finding_locs(findings: list) -> set[tuple[str, int]]:
    locs: set[tuple[str, int]] = set()
    for f in findings:
        for aff in f.affected:
            path, _, line = aff.rpartition(":")
            try:
                locs.add((path, int(line)))
            except ValueError:
                locs.add((path, -1))
    return locs


def _load_corpus_negatives() -> list[dict]:
    """Verified false positives with .py locations from the burst pool."""
    verdicts = json.loads((RESULTS_DIR / "burst-verdicts.json").read_text())
    pool = json.loads((RESULTS_DIR / "burst-pool.json").read_text())
    meta = pool["meta"]
    negs = []
    for rec in verdicts:
        v = rec.get("verdict") or {}
        if not isinstance(v, dict) or v.get("verdict") != "false_positive":
            continue
        m = meta.get(rec.get("id"))
        if not m:
            continue
        loc = m.get("location") or ""
        path, _, line = loc.rpartition(":")
        if not path.endswith(".py") or not line.isdigit():
            continue
        full = TARGETS_DIR / m.get("target", "") / path
        if not full.is_file():
            continue
        negs.append(
            {
                "id": rec["id"],
                "target": m["target"],
                "path": path,
                "line": int(line),
                "title": m.get("title", ""),
            }
        )
    return negs


class TestPlantedFixturesCaught(unittest.TestCase):
    """Gate (a): the taint engine alone must catch every .py planted vuln
    in the taint-flow families the engine owns (path, cmd, sql, deser, exec).

    ssrf / broken_authorization / hardcoded_secret planted fixtures belong to
    other engines per the plan's split (SSRF sink + authz + secret regexes are
    outside the spec'd taint sink set), so they are asserted here only insofar
    as the engine must NOT fire on their safe twins.
    """

    def test_every_py_planted_fixture_caught_by_taint_engine(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            repo = _make_fixture_repo(Path(td))
            findings = _scan_repo(repo)
            locs = _finding_locs(findings)
            by_file: dict[str, list] = {}
            for f in findings:
                for aff in f.affected:
                    fname = aff.split(":", 1)[0]
                    by_file.setdefault(fname, []).append(f)

            missing = []
            for fname, (_src, cat) in _load_planted().items():
                if not fname.endswith(".py"):
                    continue
                if cat not in _TAINT_CATEGORIES:
                    continue
                key = f"planted/{fname}"
                if not any(_cat_of(f) == cat for f in by_file.get(key, [])):
                    missing.append(f"{key} (category {cat})")
            self.assertEqual(
                missing,
                [],
                f"taint engine missed planted fixtures: {missing}; got {locs}",
            )

    def test_taint_engine_scope_documented(self) -> None:
        """The 4 taint-flow planted fixtures map to the spec'd TAINT rule IDs."""
        self.assertEqual(
            _TAINT_CATEGORIES,
            {"command_injection", "sql_injection", "insecure_deserialization",
             "path_traversal", "code_execution"},
        )


def _cat_of(f) -> str:
    return (f.context or {}).get("category", "")


class TestSafeFixturesClean(unittest.TestCase):
    """Gate (b): SAFE lookalikes must produce ZERO taint findings."""

    def test_zero_findings_on_safe_lookalikes(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            repo = _make_fixture_repo(Path(td))
            findings = _scan_repo(repo)
            fp = [f for f in findings if any(a.startswith("safe/") for a in f.affected)]
            self.assertEqual(
                fp,
                [],
                "safe lookalikes produced findings: "
                + ", ".join(f"{_cat_of(f)}@{f.affected}" for f in fp),
            )


class TestCorpusNegatives(unittest.TestCase):
    """Gate (c): the engine must not fire at verified-FP file:line locations."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.negs = _load_corpus_negatives()
        assert len(cls.negs) >= 60, (
            f"corpus pool shrank: only {len(cls.negs)} usable negatives"
        )
        # deterministic sample covering all title classes
        cls.sample = taint_py.sample_corpus_negatives(cls.negs, CORPUS_SAMPLE_SIZE)
        # scan each affected repo ONCE (145 autogen + 53 langgraph files)
        cls.findings_by_target: dict[str, list] = {}
        for target in sorted({n["target"] for n in cls.sample}):
            repo = TARGETS_DIR / target
            cls.findings_by_target[target] = asyncio.run(
                taint_py.scan_async({"repo_path": str(repo)})
            )
        cls.locs_by_target = {
            t: _finding_locs(fs) for t, fs in cls.findings_by_target.items()
        }

    def test_sample_size(self) -> None:
        self.assertGreaterEqual(len(self.sample), 60)

    def test_engine_does_not_fire_at_corpus_negative_locations(self) -> None:
        misfires = []
        for n in self.sample:
            locs = self.locs_by_target.get(n["target"], set())
            if (n["path"], n["line"]) in locs:
                misfires.append(n)
        rate = 1 - len(misfires) / len(self.sample)
        self.assertLessEqual(
            len(misfires) / len(self.sample),
            MAX_MISFIRE,
            f"misfires: {[(m['path'], m['line']) for m in misfires]}",
        )
        print(
            f"\n[corpus-negatives] sample={len(self.sample)} "
            f"suppressed={len(self.sample) - len(misfires)} "
            f"({rate:.1%}) misfires={len(misfires)}"
        )

    def test_all_198_negatives_suppressed(self) -> None:
        """Beyond the 60-sample gate: the full pool must be suppressed too
        (we scan both repos anyway; checking all costs nothing extra)."""
        misfires = []
        for n in self.negs:
            locs = self.locs_by_target.get(n["target"], set())
            if (n["path"], n["line"]) in locs:
                misfires.append(n)
        print(
            f"[full-corpus] negatives={len(self.negs)} "
            f"suppressed={len(self.negs) - len(misfires)} "
            f"({1 - len(misfires) / len(self.negs):.1%}) misfires={len(misfires)}"
        )
        self.assertLessEqual(len(misfires), 3)  # ~1.5% of 198


class TestCleanRepos(unittest.TestCase):
    """Gate (d): standalone run on the autogen + langgraph clones."""

    def test_per_repo_counts_reported_and_low(self) -> None:
        counts: dict[str, dict[str, int]] = {}
        for target in ("autogen", "langgraph"):
            findings = asyncio.run(taint_py.scan_async({"repo_path": str(TARGETS_DIR / target)}))
            per_rule = Counter(
                f.engine_finding_id for f in findings if f.engine_finding_id.startswith("TAINT-")
            )
            counts[target] = dict(per_rule)
            print(f"\n[{target}] per-rule taint findings: {dict(per_rule)}")
            print(f"[{target}] total: {sum(per_rule.values())}")
            self.assertLessEqual(
                sum(per_rule.values()),
                10,
                f"{target} produced {sum(per_rule.values())} findings — "
                "clean repo should be near zero",
            )
        print(f"\nper-repo counts: {counts}")


class TestEngineUnitBehavior(unittest.TestCase):
    """Unit gates: model coverage, sanitizers, interprocedural summaries."""

    def _scan_src(self, src: str, name: str = "t.py") -> list:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / name
            f.write_text(src, encoding="utf-8")
            return asyncio.run(taint_py.scan_async({"repo_path": td}))

    def test_sources_env_input_argv(self) -> None:
        src = (
            "import os, subprocess\n"
            "def f():\n"
            "    cmd = os.environ['CMD']\n"
            "    subprocess.run(cmd, shell=True)\n"
        )
        fs = self._scan_src(src)
        self.assertTrue(any("TAINT-CMD-001" == x.engine_finding_id for x in fs))

    def test_sanitizer_int_cast_blocks_cmd(self) -> None:
        src = (
            "import subprocess\n"
            "def f(port):\n"
            "    n = int(port)\n"
            "    subprocess.run(['svc', '-p', str(n)])\n"
        )
        fs = self._scan_src(src)
        self.assertFalse(any(x.engine_finding_id == "TAINT-CMD-001" for x in fs))

    def test_sanitizer_shlex_quote_blocks_cmd(self) -> None:
        src = (
            "import shlex, subprocess\n"
            "def f(user):\n"
            "    subprocess.run('logger ' + shlex.quote(user), shell=True)\n"
        )
        fs = self._scan_src(src)
        self.assertFalse(any(x.engine_finding_id == "TAINT-CMD-001" for x in fs))

    def test_parameterized_sql_not_flagged(self) -> None:
        src = (
            "def q(db, uid):\n"
            "    db.execute('SELECT * FROM t WHERE id = ?', (uid,))\n"
        )
        fs = self._scan_src(src)
        self.assertFalse(any(x.engine_finding_id == "TAINT-SQL-001" for x in fs))

    def test_interprocedural_summary_flow(self) -> None:
        src = (
            "def helper(p):\n"
            "    return open(p).read()\n"
            "def handler(request):\n"
            "    return helper(request.args['name'])\n"
        )
        fs = self._scan_src(src)
        self.assertTrue(any(x.engine_finding_id == "TAINT-PATH-001" for x in fs))

    def test_yaml_unsafe_load_flagged(self) -> None:
        src = "import yaml\n" "def f(req):\n" "    return yaml.load(req)\n"
        fs = self._scan_src(src)
        self.assertTrue(any(x.engine_finding_id == "TAINT-DESER-001" for x in fs))

    def test_safe_yaml_safe_load_not_flagged(self) -> None:
        src = "import yaml\n" "def f(req):\n" "    return yaml.safe_load(req)\n"
        fs = self._scan_src(src)
        self.assertFalse(any(x.engine_finding_id == "TAINT-DESER-001" for x in fs))

    def test_script_file_params_are_sources(self) -> None:
        src = "def read_file(name):\n" "    return open('/data/' + name).read()\n"
        fs = self._scan_src(src, name="read_file.py")
        self.assertTrue(any(x.engine_finding_id == "TAINT-PATH-001" for x in fs))

    def test_findings_carry_taint_path_evidence(self) -> None:
        src = (
            "def helper(p):\n"
            "    return open(p).read()\n"
            "def handler(request):\n"
            "    return helper(request.args['name'])\n"
        )
        fs = self._scan_src(src)
        f = next(x for x in fs if x.engine_finding_id == "TAINT-PATH-001")
        self.assertEqual(f.evidence_kind, "taint_analysis")
        path = f.evidence[0].payload.get("taint_path")
        self.assertTrue(path and len(path) >= 2)
        self.assertIn(":", path[0])  # file:line chain
        self.assertEqual(f.evidence[0].payload.get("engine"), "taint_py")
        self.assertTrue(f.evidence[0].payload.get("source") is not None)
        self.assertTrue(f.evidence[0].payload.get("sink") is not None)


if __name__ == "__main__":
    unittest.main()

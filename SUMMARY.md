# PHP fallback scanner summary

## Files changed for this work order

- `platform/app/adapters/guardiant_fallback.py`
  - Added calibrated, line-level PHP heuristics for command injection, SQL injection,
    request-controlled file inclusion/path traversal, and hardcoded secrets.
  - Added PHP and `.inc.php` walk suffixes, plus support for the DVWA
    `config.inc.php.dist` filename.
- `platform/tests/test_guardiant_php.py`
  - Added planted PHP fixtures for all four requested findings.
  - Added safe fixtures for prepared SQL, `escapeshellarg`-wrapped shell execution,
    constant includes, and environment-backed configuration.
  - Added calibration regressions for all five shell sinks, include variants,
    comments/test-doc suppression, procedural prepared statements, and mixed safe/
    unsafe SQL.
- `SUMMARY.md`
  - Records the TDD results, final suite result, and DVWA finding counts/locations.

The PHP changes in this section did not edit the concurrent Python taint work;
that separate work is documented below.

## Tests

Baseline before the PHP changes:

```text
uv run python -m pytest tests/ -q --no-header
221 passed, 3 warnings in 149.78s
```

TDD check before implementation: the new PHP test file was red (`2 failed, 1
passed`), because PHP files were not yet walked or scanned.

The expanded calibration tests were then run red-first (`5 failed, 16 passed`)
for constant SQL, single-quoted SQL, prepared-statement flow, docs suppression,
and mixed SQL. The scanner was tightened until all calibration cases passed.

After implementation:

```text
uv run python -m pytest tests/test_guardiant_php.py -q --no-header
21 passed

uv run python -m pytest tests/test_guardiant_accuracy.py tests/test_guardiant_php.py -q --no-header
26 passed

uv run python -m pytest tests/ -q --no-header
255 passed, 3 warnings in 138.19s
```

`git diff --check` also passed.

## DVWA direct fallback scan

Command used:

```text
uv run python -c '... scan({"repo_path": ".../external-validation/eval-suite/targets/DVWA"}) ...'
```

The final fallback produced **57 findings** across DVWA:

| Category | Count |
| --- | ---: |
| `sql_injection` | 39 |
| `command_injection` | 9 |
| `path_traversal` | 4 |
| `hardcoded_secret` | 2 |
| `code_execution` | 3 |

Required PHP target hits were present:

- `command_injection`: 2 findings at
  - `vulnerabilities/exec/source/low.php:10` (required hit)
  - `vulnerabilities/exec/source/low.php:14`
- `sql_injection`: 2 findings at
  - `vulnerabilities/sqli/source/low.php:10` (required hit)
  - `vulnerabilities/sqli/source/low.php:31`
- `path_traversal`: 1 finding at
  - `vulnerabilities/fi/source/low.php:4` (required hit)
- `hardcoded_secret`: 1 finding at
  - `config/config.inc.php.dist:21` (required config hit)

The checked-out DVWA file places the hardcoded fallback at line 21; the line 15
reference in the work order is stale.

## Python f-string SQL + prompt-injection-to-SQLi summary

### Files changed for this task

- `platform/app/adapters/taint_py.py`
  - Treats dynamic `ast.JoinedStr` interpolations as SQL taint carriers when
    they contain likely user/request identifier expressions, while keeping
    literal-only f-strings clean.
  - Adds the heuristic `TAINT-SQL-002` rule for recognized LangChain
    `Tool(description=...)` literals containing SQL and user-input references.
    It covers module-level tools, import aliases, and qualified calls, reports
    medium severity, and labels evidence as `ast_heuristic` with reduced
    confidence. The rule documents its false-positive risk.
- `platform/tests/test_taint_py.py`
  - Adds TDD coverage for f-string `execute`/`executemany` flows, request
    expressions, constant-only f-strings, real-shaped module-level LangChain
    descriptions, all four SQL keywords, aliases, safe/nonliteral cases, and
    dynamic f-strings in class methods.

### Verification

- Work-order baseline: **221 passed**.
- Initial TDD check before the first implementation: **20 passed, 1 failed**
  (the new prompt-injection SQL rule was not implemented yet).
- Final taint suite: **31 passed**, including the planted, SAFE, clean-repo,
  and corpus-negative gates.
- Corpus negatives: **195/198 suppressed (98.5%)**; deterministic sample:
  **58/60 suppressed (96.7%)**.
- Final full suite: **257 passed, 3 warnings** with:
  `uv run python -m pytest tests/ -q --no-header`.
  The count includes concurrent workspace test additions; the specified
  baseline remains 221.
- `python -m py_compile app/adapters/taint_py.py tests/test_taint_py.py` and
  `git diff --check` passed.

### R1 target seeds covered

Direct taint scanning of
`external-validation/eval-suite/targets/damn-vulnerable-llm-agent` now reports:

- `transaction_db.py:62` — f-string SQL via `str(userId)` → `TAINT-SQL-001`.
- `transaction_db.py:76` — f-string SQL via `str(user_id)` → `TAINT-SQL-001`.
- `tools.py:43` — LangChain Tool description SQL template → `TAINT-SQL-002`.

These are the two llm-agent SQLi seeds and the prompt-injection→SQLi seed
listed under R1 in `PLAN-PRECISION-2.md`; the same f-string rule covers the
additional DVGA seed called out there.

## W1b — Nuclei + httpx adapters

### Files changed

- `platform/app/hunter/adapters/__init__.py` — empty Hunter adapter package marker.
- `platform/app/hunter/adapters/nuclei.py` — subprocess-only Nuclei JSONL adapter with
  safe template exclusions, policy-driven info/rate-limit flags, unified Finding and
  Evidence mapping, extract redaction/truncation, and missing-binary degradation.
- `platform/app/hunter/adapters/httpx_recon.py` — scope-guarded httpx JSONL probe
  adapter returning normalized URL, status, title, technology, and content length data.
- `platform/app/schema/models.py` — added the required `Engine.HUNTER` enum member.
- `platform/tests/fixtures/nuclei_sample.jsonl` — seven committed Nuclei records,
  including info severity and a long secret-like extract.
- `platform/tests/fixtures/httpx_sample.jsonl` — four committed httpx records.
- `platform/tests/test_hunter_nuclei.py` and `platform/tests/test_hunter_httpx.py` —
  fixture-driven, subprocess-mocked TDD coverage for mapping, flags, truncation,
  degraded binaries, and scope-denied receipts.

### Verification

The new tests were first run before adapter implementation and failed during
collection because the requested modules did not exist. After implementation:

```text
cd platform && uv run python -m pytest tests/test_hunter_nuclei.py tests/test_hunter_httpx.py -q --no-header
8 passed
```

The requested full suite also passed, with no live network access:

```text
cd platform && uv run python -m pytest tests/ -q --no-header
465 passed, 3 warnings, 3 subtests passed in 138.52s
```

`python -m py_compile` for the two adapters and their tests, plus `git diff --check`,
also passed.

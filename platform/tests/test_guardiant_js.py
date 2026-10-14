"""Public-scan regressions for bounded, block-local JavaScript mini-taint.

Locations point to the sink call's opening line, including multiline calls.
Helper parameters are potential SQL inputs; basename sanitizes paths only.
Destructuring, loops, and interprocedural propagation are outside this suite.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from textwrap import dedent

import pytest

from app.adapters import guardiant_fallback


def _case(name, source, *expected, filename="routes.js"):
    return pytest.param(filename, dedent(source).strip() + "\n", expected, id=name)


@pytest.mark.parametrize(
    "filename,source,expected",
    [
        _case("path_join_alias", """
            const fs = require('fs');
            const path = require('path');
            const DIR = '/data';
            function download(req, res) {
              const full = path.join(DIR, req.query.file);
              fs.readFile(full, (err, data) => res.send(data));
            }
        """, ("path_traversal", 6)),
        _case("exec_quoted_body_template", """
            const { exec } = require('child_process');
            function ping(req, res) {
              exec(`ping -c 2 "${req.body.host}"`);
            }
        """, ("command_injection", 3)),
        _case("pool_concat_params", """
            const pool = require('./pool');
            function user(req, res) {
              pool.query('SELECT * FROM users WHERE id = ' + req.params.id);
            }
        """, ("sql_injection", 3)),
        _case("mysql_template_query_and_response", """
            const mysql = require('mysql');
            function search(req, res) {
              mysql.query(`SELECT * FROM items WHERE name = '${req.query.q}'`, (err, rows) => {
                res.send(rows);
              });
            }
        """, ("sql_injection", 3)),
        _case("exec_file_fixed_binary_argv_safe", """
            const { execFile } = require('child_process');
            function ping(req, res) {
              execFile('ping', ['-c', '2', req.body.host]);
            }
        """),
        _case("pool_bound_parameters_safe", """
            const pool = require('./pool');
            function user(req, res) {
              pool.query('SELECT * FROM users WHERE id = $1 AND name = $2', [req.params.id, req.query.name]);
            }
        """),
        _case("read_file_constant_safe", """
            const fs = require('fs');
            function download(req, res) {
              fs.readFile('/data/info.txt', (err, data) => res.send(data));
            }
        """),
        _case("basename_join_safe", """
            const fs = require('fs');
            const path = require('path');
            const DIR = '/data';
            function download(req, res) {
              const full = path.join(DIR, path.basename(req.query.file));
              fs.readFile(full, (err, data) => res.send(data));
            }
        """),
        _case("basename_through_aliases_safe", """
            const fs = require('fs');
            const path = require('path');
            const DIR = '/data';
            function download(req, res) {
              const raw = req.query.file;
              const name = path.basename(raw);
              const alias = name;
              const full = path.join(DIR, alias);
              const target = full;
              fs.readFile(target, (err, data) => res.send(data));
            }
        """),
        _case("cookies_multihop_aliases", """
            const fs = require('fs');
            const path = require('path');
            function download(req, res) {
              const name = req.cookies.file;
              const alias = name;
              const copied = alias;
              const full = path.join('/data', copied);
              fs.readFile(full, (err, data) => res.send(data));
            }
        """, ("path_traversal", 8)),
        _case("write_file_tainted_path", """
            const fs = require('fs');
            function save(req, res) {
              const full = req.body.file;
              fs.writeFile(full, 'fixed content', () => {});
            }
        """, ("path_traversal", 4)),
        _case("append_file_tainted_path", """
            const fs = require('fs');
            function save(req, res) {
              const full = req.query.file;
              fs.appendFile(full, 'fixed content', () => {});
            }
        """, ("path_traversal", 4)),
        _case("write_file_tainted_content_safe", """
            const fs = require('fs');
            function save(req, res) {
              fs.writeFile('/data/output.txt', req.body.content, () => {});
            }
        """),
        _case("append_file_tainted_content_safe", """
            const fs = require('fs');
            function save(req, res) {
              fs.appendFile('/data/output.txt', req.body.content, () => {});
            }
        """),
        _case("multiline_sql_assignment_and_sink", """
            const pool = require('./pool');
            function user(req, res) {
              const query =
                'SELECT * FROM users WHERE id = ' +
                req.params.id;
              pool.query(
                query,
                (err, rows) => res.send(rows)
              );
            }
        """, ("sql_injection", 6)),
        _case("handler_local_scope_isolated", """
            const fs = require('fs');
            app.get('/download', (req, res) => {
              const full = req.query.file;
              fs.readFile(full, (err, data) => res.send(data));
            });
            app.get('/info', (req, res) => {
              const full = '/data/info.txt';
              fs.readFile(full, (err, data) => res.send(data));
            });
        """, ("path_traversal", 4)),
        _case("constant_overwrite_clears_taint", """
            const fs = require('fs');
            function download(req, res) {
              let full = req.query.file;
              full = '/data/info.txt';
              fs.readFile(full, (err, data) => res.send(data));
            }
        """),
        _case("comments_are_not_code", """
            const { exec } = require('child_process');
            const fs = require('fs');
            const pool = require('./pool');
            function example(req, res) {
              // exec(req.body.command);
              /*
              pool.query('SELECT * FROM users WHERE id = ' + req.params.id);
              fs.readFile(req.query.file, () => {});
              */
              res.send('ok');
            }
        """),
        _case("string_contents_are_not_code", """
            const { exec } = require('child_process');
            const fs = require('fs');
            const pool = require('./pool');
            function example(req, res) {
              const commandExample = "exec(req.body.command)";
              const sqlExample = "pool.query('SELECT ' + req.query.q)";
              const pathExample = `fs.readFile(req.query.file)`;
              res.send([commandExample, sqlExample, pathExample]);
            }
        """),
        _case("regex_exec_with_child_process_import_safe", """
            const { exec } = require('child_process');
            function match(req, res) {
              const regex = /[a-z]+/;
              res.send(regex.exec(req.query.text));
            }
        """),
        _case("spawn_fixed_binary_argv_safe", """
            const { spawn } = require('child_process');
            function ping(req, res) {
              spawn('ping', ['-c', '2', req.body.host]);
            }
        """),
        _case("spawn_interpolated_shell_command", """
            const { spawn } = require('child_process');
            function ping(req, res) {
              spawn(`ping -c 2 ${req.body.host}`, [], { shell: true });
            }
        """, ("command_injection", 3)),
        _case("basename_does_not_sanitize_shell", """
            const path = require('path');
            const { exec } = require('child_process');
            function ping(req, res) {
              const host = path.basename(req.body.host);
              exec('ping -c 2 ' + host);
            }
        """, ("command_injection", 5)),
        _case("basename_does_not_sanitize_sql", """
            const path = require('path');
            const pool = require('./pool');
            function search(req, res) {
              const q = path.basename(req.query.q);
              pool.query("SELECT * FROM items WHERE name = '" + q + "'");
            }
        """, ("sql_injection", 5)),
        _case("dynamic_order_by_with_bound_value", """
            const pool = require('./pool');
            function users(req, res) {
              const query = 'SELECT * FROM users WHERE id = $1 ORDER BY ' + req.query.sort;
              pool.query(query, [req.params.id]);
            }
        """, ("sql_injection", 4)),
        _case("helper_username_password_concat", """
            const mysql = require('mysql');
            function login(username, password) {
              const query = "SELECT * FROM users WHERE username = '" + username + "' AND password = '" + password + "'";
              return mysql.query(query);
            }
        """, ("sql_injection", 4), filename="Model/db.js"),
        _case("helper_password_concat", """
            const mysql = require('mysql');
            function byPassword(password) {
              return mysql.query("SELECT * FROM users WHERE password = '" + password + "'");
            }
        """, ("sql_injection", 3), filename="Model/db.js"),
        _case("helper_q_template", """
            const mysql = require('mysql');
            function search(q) {
              const query = `SELECT * FROM items WHERE name LIKE '%${q}%'`;
              return mysql.query(query);
            }
        """, ("sql_injection", 4), filename="Model/db.js"),
        _case("helper_sort_template_with_bound_value", """
            const pool = require('./pool');
            function users(username, sort) {
              const query = `SELECT * FROM users WHERE username = $1 ORDER BY ${sort}`;
              return pool.query(query, [username]);
            }
        """, ("sql_injection", 4), filename="Model/db.js"),
        _case("helper_static_sql_safe", """
            const mysql = require('mysql');
            function users(username, password, q, sort) {
              const query = 'SELECT * FROM users ORDER BY username';
              return mysql.query(query);
            }
        """, filename="Model/db.js"),
        _case("helper_bound_credentials_safe", """
            const pool = require('./pool');
            function login(username, password) {
              const query = 'SELECT * FROM users WHERE username = $1 AND password = $2';
              return pool.query(query, [username, password]);
            }
        """, filename="Model/db.js"),
        _case("helper_bound_search_safe", """
            const mysql = require('mysql');
            function search(q) {
              return mysql.query('SELECT * FROM items WHERE name = ?', [q]);
            }
        """, filename="Model/db.js"),
        _case("distinct_sinks_reported_once_each", """
            const fs = require('fs');
            function update(req, res) {
              const full = req.cookies.file;
              fs.readFile(full, () => {});
              fs.appendFile(full, 'fixed content', () => {});
            }
        """, ("path_traversal", 4), ("path_traversal", 5)),
    ],
)
def test_js_mini_taint(tmp_path: Path, filename, source, expected) -> None:
    target = tmp_path / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")

    findings = asyncio.run(guardiant_fallback.scan({"repo_path": str(tmp_path)}))
    actual = [
        ((finding.context or {}).get("category"), tuple(finding.affected))
        for finding in findings
    ]
    assert len(actual) == len(set(actual)), f"Duplicate category/sink findings: {actual}"
    assert sorted(actual) == sorted(
        (category, (f"{filename}:{line}",)) for category, line in expected
    ), f"Unexpected public scan results: {actual}"

    for finding in findings:
        assert finding.evidence_kind == "static_analysis"
        assert finding.context["discoveredBy"] == "guardiant_fallback"
        assert finding.evidence, "Static findings must include scan evidence"
        for evidence in finding.evidence:
            assert evidence.verified is False
            assert evidence.payload["fallback_scanner"] is True
            assert evidence.payload["category"] == finding.context["category"]
            assert f"{evidence.payload['file']}:{evidence.payload['line']}" in finding.affected

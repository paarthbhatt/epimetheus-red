"""External validation campaign driver.

Runs the five Epimetheus Red engines against cloned public OSS targets
(local static + local stdio MCP servers only — no hosted-target traffic).

Usage (from platform/):
    uv run python ../external-validation/run_campaign.py <name> <repo_path> [mcp_json]

    mcp_json (optional): JSON dict, e.g.
      {"command": "/abs/node", "args": ["/abs/dist/index.js", "/abs/allowed_dir"]}

Every run gets a fresh SQLite DB at external-validation/results/<name>.db so
all findings in it belong to this campaign. Findings are exported to
external-validation/results/<name>.json with the campaign summary.
"""
from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PLATFORM = Path(__file__).resolve().parent.parent / "platform"
sys.path.insert(0, str(PLATFORM))

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def export_findings(db_path: Path, out_path: Path, summary: dict, target_name: str) -> int:
    """Export every finding in this campaign's dedicated DB to JSON."""
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM findings").fetchall()
    conn.close()
    findings = []
    for r in rows:
        f = dict(r)
        for col in ("affected", "evidence", "context"):
            if col in f and isinstance(f[col], str):
                try:
                    f[col] = json.loads(f[col])
                except (json.JSONDecodeError, TypeError):
                    pass
        findings.append(f)
    payload = {
        "target": target_name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "findings": findings,
    }
    out_path.write_text(json.dumps(payload, indent=2, default=str))
    return len(findings)


async def run_one(name: str, repo_path: str, mcp_spec: dict | None) -> dict:
    from app.graph.store import init_db
    from app.campaign.runner import run_campaign

    db_path = RESULTS_DIR / f"{name}.db"
    if db_path.exists():
        db_path.unlink()
    init_db(db_path)

    target: dict = {"repo_path": str(Path(repo_path).resolve())}
    if mcp_spec:
        target["mcp_server"] = mcp_spec

    t0 = datetime.now(timezone.utc)
    summary = await run_campaign(target)
    elapsed = (datetime.now(timezone.utc) - t0).total_seconds()

    n = export_findings(db_path, RESULTS_DIR / f"{name}.json", summary, name)
    return {"name": name, "findings": n, "elapsed_s": round(elapsed, 1),
            "summary": {k: v for k, v in summary.items() if k != "attack_paths"}}


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    name, repo_path = sys.argv[1], sys.argv[2]
    mcp_spec = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    result = asyncio.run(run_one(name, repo_path, mcp_spec))
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()

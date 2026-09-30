import asyncio, json, sys
from app.adapters import guardiant_fallback

async def main():
    targets = {
        "mcp-filesystem-server": "/home/batman/mcp-clones/mcp-filesystem-server",
        "mcp-playwright": "/home/batman/mcp-clones/mcp-playwright/src",
        "dbhub": "/home/batman/mcp-clones/dbhub/src",
        "servers-fetch": "/home/batman/mcp-clones/servers/src/fetch/src",
    }
    summary = {}
    for name, path in targets.items():
        findings = await guardiant_fallback.scan({"repo_path": path})
        rows = []
        for f in findings:
            rows.append({
                "engine_finding_id": f.engine_finding_id,
                "severity": getattr(f.severity, "value", str(f.severity)),
                "title": f.title,
                "affected": f.affected,
            })
        summary[name] = {"count": len(rows), "findings": rows}
    print(json.dumps(summary, indent=2))

asyncio.run(main())

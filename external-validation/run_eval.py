"""Recall/precision eval: run full campaigns against known-truth targets.

For each manifest target: campaign (all engines, AI-mode Guardiant, taint
merged) with verify=True via HcnsecBackend. Scores findings against the
manifest's seeded-bug locations (file:line, class). Writes one JSON per
target plus a final matrix.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

REPO = Path.home() / "company/intel/epimetheus-red"
EV = REPO / "external-validation"
MANIFEST = EV / "eval-suite/manifest.json"
RESULTS = EV / "results/eval"

sys.path.insert(0, str(REPO / "platform"))

from app.campaign.runner import run_campaign  # noqa: E402
from app.verify.llm_verifier import HcnsecBackend  # noqa: E402


def _loc_key(affected: list[str]) -> set[tuple[str, str]]:
    """Extract (basename, line-or-None) keys from affected strings."""
    keys = set()
    for a in affected or []:
        path, _, ln = a.partition(":")
        keys.add((os.path.basename(path), ln or None))
    return keys


async def run_one(name: str, entry: dict, backend: HcnsecBackend) -> dict:
    target = {"name": name, "repo_path": str(EV / f"eval-suite/targets/{name}")}
    summary = await run_campaign(target, verify=True, verify_backend=backend)

    # ground truth: (basename(file), line) -> class
    truth = {}
    for b in entry["bug_classes"]:
        base = os.path.basename(b["file"].replace("\\", "/"))
        truth[(base, str(b.get("line", "") or ""))] = b["class"]

    findings = summary.get("findings_detail") or []
    hits, misses = [], []
    matched_truth = set()
    for f in findings:
        fkeys = _loc_key(f.get("affected") or [])
        fclass = (f.get("context") or {}).get("category") or ""
        verdict = (f.get("context") or {}).get("verification", {}).get("status")
        hit = None
        for k in fkeys:
            for tk, tcls in truth.items():
                if k[0] == tk[0] and (k[1] is None or tk[1] in (None, "", k[1])):
                    hit = (tk, tcls)
                    break
            if hit:
                break
        if hit:
            matched_truth.add(hit[0])
            hits.append({"finding": f.get("finding_id"), "title": f.get("title"),
                         "truth_class": hit[1], "verdict": verdict})
        else:
            misses.append({"finding": f.get("finding_id"), "title": f.get("title"),
                           "loc": list(fkeys)[:1], "verdict": verdict})

    matrix = {
        "target": name,
        "campaign_id": summary.get("campaign_id") or summary.get("summary", {}).get("campaign_id"),
        "guardiant_mode": summary.get("guardiant_mode") or summary.get("summary", {}).get("guardiant_mode"),
        "total_findings": len(findings),
        "verify": summary.get("verify") or summary.get("summary", {}).get("verify"),
        "seeded_bugs": len(truth),
        "seeded_bugs_found": len(matched_truth),
        "recall": round(len(matched_truth) / len(truth), 3) if truth else None,
        "hits": hits,
        "non_seeded_findings": len(misses),
        "misses": misses[:25],
    }
    out = RESULTS / f"{name}.json"
    out.write_text(json.dumps(matrix, indent=1, default=str))
    print(f"[{name}] findings={matrix['total_findings']} seeded={matrix['seeded_bugs']} "
          f"found={matrix['seeded_bugs_found']} recall={matrix['recall']} "
          f"non_seeded={matrix['non_seeded_findings']}", flush=True)
    return matrix


async def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text())
    if isinstance(manifest, dict):
        manifest = manifest.get("targets") or manifest.get("entries") or []
    backend = HcnsecBackend()
    matrices = []
    for entry in manifest:
        name = entry["name"]
        try:
            matrices.append(await run_one(name, entry, backend))
        except Exception as exc:  # keep going; report at the end
            print(f"[{name}] FAILED: {type(exc).__name__}: {exc}", flush=True)
            matrices.append({"target": name, "error": str(exc)})

    (RESULTS / "_matrix.json").write_text(json.dumps(matrices, indent=1, default=str))
    print("\n=== RECALL MATRIX ===", flush=True)
    for m in matrices:
        if "error" in m:
            print(f"{m['target']:42s} ERROR: {m['error'][:60]}")
        else:
            print(f"{m['target']:42s} recall={m['recall']} "
                  f"({m['seeded_bugs_found']}/{m['seeded_bugs']}) "
                  f"non_seeded={m['non_seeded_findings']}")


if __name__ == "__main__":
    asyncio.run(main())

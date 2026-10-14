"""Full 7-target AI-mode eval sweep — the headline measured-recall run.

Per target: run_lifecycle (AI-mode Guardiant agents + taint) with verify via
OmnirushBackend (quality-tracking runtime, per Parth). Sequential by design —
omnirush shares one CLI session. Scores each result against the manifest
ground truth and writes external-validation/results/eval/_aimode-sweep.json.
"""

import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

REPO = Path.home() / "company/intel/epimetheus-red"
PLATFORM = REPO / "platform"
EV = REPO / "external-validation"
SUITE = EV / "eval-suite/targets"
OUT = EV / "results/eval"
MANIFEST = EV / "eval-suite/manifest.json"

sys.path.insert(0, str(PLATFORM))

os.environ.setdefault("GUARDIANT_ENABLE_AI", "1")
os.environ.setdefault("GUARDIANT_AI_PROVIDER", "openai")


def manifest_targets():
    return json.load(open(MANIFEST))


def norm_paths(text):
    """Strip target-root prefixes so finding locations compare to manifest files."""
    return text


def load_locations(bundle):
    """(file, line, status, confidence, title) for every verified finding."""
    rows = []
    for f in bundle.get("confirmed_findings", []):
        aff = (f.get("affected") or [""])[0]
        m = re.match(r"(.+?):(\d+)$", aff)
        path, line = (m.group(1), int(m.group(2))) if m else (aff, None)
        v = (f.get("context") or {}).get("verification") or {}
        rows.append((path, line, "confirmed", v.get("confidence"), f.get("title", "")))
    # needs_review + suspected_fp live in the campaign store; the bundle only
    # carries confirmed. Pull the rest from stages.attack if serialized.
    attack = bundle.get("stages", {}).get("attack", {})
    for f in attack.get("other_findings", []):
        aff = (f.get("affected") or [""])[0]
        m = re.match(r"(.+?):(\d+)$", aff)
        path, line = (m.group(1), int(m.group(2))) if m else (aff, None)
        v = (f.get("context") or {}).get("verification") or {}
        rows.append((path, line, v.get("status", "unknown"), v.get("confidence"), f.get("title", "")))
    return rows


def score(bundle, target):
    """Ground-truth match: a seed is HIT if any finding's path contains the
    seed's file path (basename-or-suffix) with line within +/-5."""
    locs = load_locations(bundle)
    hits, misses = [], []
    for bug in target["bug_classes"]:
        seed_file = bug["file"]
        seed_line = bug.get("line")
        matched = None
        for path, line, status, conf, title in locs:
            if seed_file in path or path.endswith(seed_file) or seed_file.split("/")[-1] == path.split("/")[-1]:
                if seed_line is None or line is None or abs(line - seed_line) <= 5:
                    matched = (path, line, status, conf, title)
                    break
        if matched:
            hits.append({"class": bug["class"], "file": seed_file, "line": seed_line, "match": matched})
        else:
            misses.append({"class": bug["class"], "file": seed_file, "line": seed_line})
    seeded_total = len(target["bug_classes"])
    return {
        "seeded_total": seeded_total,
        "hits": hits,
        "misses": misses,
        "recall_any": len(hits) / seeded_total if seeded_total else 0.0,
        "recall_confirmed": sum(1 for h in hits if h["match"][2] == "confirmed") / seeded_total if seeded_total else 0.0,
        "locations": locs,
    }


async def run_one(target):
    from app.lifecycle import run_lifecycle
    from app.verify.llm_verifier import OmnirushBackend

    backend = OmnirushBackend()
    repo = str(SUITE / target["name"])
    out_dir = str(OUT / f"aimode-{target['name']}")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    bundle = await run_lifecycle(repo_path=repo, db_path=None, out_dir=out_dir,
                                 verify_backend=backend)
    elapsed = time.time() - t0
    result = {
        "target": target["name"],
        "lifecycle_id": bundle.get("lifecycle_id"),
        "campaign_id": bundle.get("campaign_id"),
        "degraded": bundle.get("degraded"),
        "degraded_reasons": bundle.get("degraded_reasons", []),
        "guardiant_mode": bundle.get("stages", {}).get("attack", {}).get("guardiant_mode"),
        "verify": bundle.get("stages", {}).get("verify", {}),
        "elapsed_s": round(elapsed, 1),
    }
    result.update(score(bundle, target))
    # persist the full bundle for the report
    json.dump(bundle, open(os.path.join(out_dir, "bundle.json"), "w"), indent=1, default=str)
    return result


async def main():
    targets = manifest_targets()
    results = []
    for t in targets:
        print(f"[{t['name']}] starting...", flush=True)
        try:
            r = await run_one(t)
        except Exception as e:
            r = {"target": t["name"], "error": repr(e)}
        results.append(r)
        print(f"[{t['name']}] recall_any={r.get('recall_any', 'ERR')} "
              f"confirmed={r.get('recall_confirmed', '-')} elapsed={r.get('elapsed_s', '-')}s", flush=True)
        json.dump(results, open(OUT / "_aimode-sweep.json", "w"), indent=1, default=str)
    total_seeded = sum(r.get("seeded_total", 0) for r in results)
    total_hits = sum(len(r.get("hits", [])) for r in results)
    print(f"SWEEP DONE: {total_hits}/{total_seeded} = {total_hits/max(total_seeded,1):.1%} any-status recall", flush=True)


if __name__ == "__main__":
    asyncio.run(main())

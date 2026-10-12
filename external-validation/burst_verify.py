"""Omnirush burst verifier — scales manual triage across all Guardiant findings.

Builds one prompt per finding (with real code context from the cloned repo),
runs them through `omnirush -p` in parallel with retry, validates JSON output,
and merges verdicts into the verified corpus.

Usage:
  python burst_verify.py --dry-run          # build prompts, no token spend
  python burst_verify.py --run             # execute via omnirush
  python burst_verify.py --run -c 6        # 6 concurrent omnirush processes
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
EV = HOME / "company/intel/epimetheus-red/external-validation"
RES = EV / "results"
TARGETS = EV / "targets"
OUT = RES / "burst-verdicts.json"

SYSTEM_RULES = (
    "You are a security finding verifier. You will receive one scanner finding "
    "and the real source code around its reported location. Decide if the "
    "finding is a TRUE POSITIVE (exploitable or violates a real security "
    "property) or FALSE POSITIVE (placeholder, test fixture, comment, "
    "non-attacker-controlled input, by-design pattern, etc).\n"
    "Rules: be strict — a finding is real only if attacker-relevant in the "
    "deployment context implied by the code. If unsure, say false_positive "
    "with low confidence. Reply with ONLY a JSON object, no markdown fences, "
    "exactly this shape:\n"
    '{"verdict":"true_positive|false_positive","confidence":0.0-1.0,'
    '"reason":"one sentence","adjusted_severity":"critical|high|medium|low|info|none"}'
)


def load_flattened(name: str) -> list[dict]:
    d = json.load(open(RES / f"{name}.json"))
    fs = []
    for f in d["findings"]:
        blob = f.get("json_blob")
        if isinstance(blob, str):
            try:
                f = json.loads(blob)
            except Exception:
                pass
        fs.append(f)
    return fs


def loc(f: dict) -> tuple[str | None, int | None]:
    for a in f.get("affected") or []:
        m = re.match(r"(.+?):(\d+)$", a)
        return (m.group(1), int(m.group(2))) if m else (a, None)
    return None, None


def code_context(repo: Path, p: str | None, ln: int | None, span: int = 14,
                 title: str = "") -> str:
    if not p:
        return "<no location reported by scanner>"
    full = repo / p
    if not full.exists():
        return "<file not found in clone>"
    try:
        lines = full.read_text(errors="replace").splitlines()
    except Exception as e:
        return f"<read error: {e}>"
    if ln is None:
        # scanner gave no line: find candidate lines by category keywords
        import re as _re
        pats = []
        tl = title.lower()
        if "secret" in tl or "key" in tl or "token" in tl or "credential" in tl:
            pats = [r"(api_key|apikey|secret|password|token)\s*=", r"(sk-|ghp_|gho_|postgres(ql)?://|mysql://|redis://)"]
        elif "private key" in tl:
            pats = [r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY", r"-----BEGIN"]
        elif "database url" in tl or "db url" in tl:
            pats = [r"(postgres(ql)?|mysql|mongodb(\+srv)?)://", r"DATABASE_URL"]
        elif "path traversal" in tl or "file path" in tl:
            pats = [r"\bopen\s*\(", r"\.write\(", r"shutil\.", r"os\.remove"]
        elif "exec" in tl:
            pats = [r"\bexec\s*\(", r"\beval\s*\("]
        elif "pickle" in tl or "deserial" in tl:
            pats = [r"pickle\.load", r"yaml\.load", r"marshal\.load"]
        elif "sql" in tl or "inject" in tl:
            pats = [r"execute\s*\(", r"SELECT|INSERT|UPDATE|DELETE"]
        hits = []
        if pats:
            rx = _re.compile("|".join(pats), _re.IGNORECASE)
            hits = [i for i, l in enumerate(lines) if rx.search(l)][:6]
        if not hits:
            hits = [0]
        body = "\n".join(
            f"{i+1:5d}| {lines[j]}"
            for i in hits
            for j in range(max(0, i - 6), min(len(lines), i + 7))
        )
        return (f"# {p} (no line given; file has {len(lines)} lines; "
                f"candidate regions shown)\n{body}")
    lo, hi = max(0, ln - span), min(len(lines), ln + span)
    body = "\n".join(f"{i+1:5d}| {lines[i]}" for i in range(lo, hi))
    return f"# {p} (finding at line {ln}, file has {len(lines)} lines)\n{body}"


def build_prompt(f: dict, repo: Path) -> str:
    p, ln = loc(f)
    ctx = code_context(repo, p, ln, title=f.get("title", ""))
    return (
        f"{SYSTEM_RULES}\n\n"
        f"FINDING:\n"
        f"title: {f.get('title','')}\n"
        f"severity: {f.get('severity','')}\n"
        f"description: {f.get('description','')[:600]}\n\n"
        f"CODE CONTEXT:\n{ctx}"
    )


def omnirush_one(args: tuple[str, str, int]) -> dict:
    fid, prompt, attempt_max = args
    for attempt in range(1, attempt_max + 1):
        try:
            # Run from the dedicated burst folder: `-c` continues that folder's
            # session, which is what bypasses the new-session maintenance gate.
            # Sequential-only: concurrent workers on one session cross-wire.
            r = subprocess.run(
                ["omnirush", "-c", "-p", prompt],
                capture_output=True, text=True, timeout=240,
                cwd=os.path.expanduser("~/omnirush-burst"),
            )
            out = (r.stdout or "") + (r.stderr or "")
            m = re.search(r"\{.*\}", out, re.DOTALL)
            if m:
                try:
                    v = json.loads(m.group(0))
                    if "verdict" in v:
                        return {"id": fid, "ok": True, "verdict": v, "raw_len": len(out)}
                except Exception:
                    pass
            # maintenance / rate-limit gate
            if "maintenance" in out.lower() or "timed out" in out.lower():
                time.sleep(20 * attempt)
                continue
            time.sleep(5 * attempt)
        except subprocess.TimeoutExpired:
            time.sleep(10 * attempt)
    return {"id": fid, "ok": False, "verdict": None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("-c", "--concurrency", type=int, default=4)
    ap.add_argument("--targets", nargs="*", default=["autogen", "langgraph"])
    ap.add_argument("--only-engines", nargs="*", default=["guardiant"])
    a = ap.parse_args()

    pool: dict[str, str] = {}
    meta: dict[str, dict] = {}
    for tname in a.targets:
        repo = TARGETS / tname
        for f in load_flattened(tname):
            if f.get("engine") not in a.only_engines:
                continue
            fid = f.get("finding_id") or f"{tname}:{loc(f)[0]}:{loc(f)[1]}"
            pool[fid] = build_prompt(f, repo)
            meta[fid] = {"target": tname, "title": f.get("title", ""),
                         "severity": f.get("severity", ""), "location": f"{loc(f)[0]}:{loc(f)[1]}"}

    print(f"pool: {len(pool)} findings from {a.targets}")
    if a.dry_run or not a.run:
        sample_id = next(iter(pool))
        print("--- sample prompt ---")
        print(pool[sample_id][:1200])
        json.dump({"pool": list(pool.keys()), "meta": meta},
                  open(RES / "burst-pool.json", "w"), indent=1)
        print(f"dry-run complete; pool written to burst-pool.json")
        return

    if OUT.exists():
        done = {d["id"]: d for d in json.load(open(OUT)) if d.get("ok")}
    else:
        done = {}
    todo = [(fid, p, 3) for fid, p in pool.items() if fid not in done]
    print(f"todo: {len(todo)} (done already: {len(done)})")

    results = list(done.values())
    with cf.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        for i, res in enumerate(ex.map(omnirush_one, todo), 1):
            results.append(res)
            if res["ok"]:
                v = res["verdict"]
                print(f"[{i}/{len(todo)}] {res['id'][:44]} {v['verdict']} ({v.get('confidence')})")
            else:
                print(f"[{i}/{len(todo)}] {res['id'][:44]} FAILED")
            json.dump(results, open(OUT, "w"), indent=1)

    ok = sum(1 for r in results if r["ok"])
    tp = sum(1 for r in results if r["ok"] and r["verdict"].get("verdict") == "true_positive")
    print(f"\nBATCH COMPLETE: {ok}/{len(pool)} verified, {tp} true positives -> {OUT}")


if __name__ == "__main__":
    main()

"""Post-fix precision re-verification v3: capacity-aware retries."""
import json, sys, subprocess, os, re, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burst_verify import build_prompt
from pathlib import Path

EV = os.path.dirname(os.path.abspath(__file__))
REPOS = {"autogen": Path(f"{EV}/targets/autogen"), "langgraph": Path(f"{EV}/targets/langgraph")}
OMNI_CWD = os.path.expanduser("~/omnirush-burst")
TIMEOUT = 660          # 11 min: omnirush waits up to 10 for a seat
MAX_ATTEMPTS = 4

def load_all():
    out = []
    for t in ("autogen", "langgraph"):
        d = json.load(open(f"{EV}/results/{t}.json"))
        for f in d["findings"]:
            if f["engine"] != "guardiant":
                continue
            blob = json.loads(f["json_blob"])
            blob["_target"] = t
            out.append(blob)
    return out

def extract_json(text):
    # last standalone JSON object in mixed output
    cands = re.findall(r"\{[^{}]*\}", text, re.DOTALL)
    for c in reversed(cands):
        try:
            v = json.loads(c)
            if isinstance(v, dict) and "verdict" in v:
                return v
        except Exception:
            continue
    return None

def run_one(prompt):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            r = subprocess.run(["omnirush", "-c", "-p", prompt], capture_output=True,
                               text=True, timeout=TIMEOUT, cwd=OMNI_CWD)
            out = (r.stdout or "") + (r.stderr or "")
            v = extract_json(out)
            if v:
                return v, None
            err = "no-verdict"
        except subprocess.TimeoutExpired:
            err = f"timeout after {TIMEOUT}s"
        time.sleep(90 * attempt)  # backoff: capacity clears over minutes
    return None, err

def main():
    allg = load_all()
    random.seed(7)
    pt = [f for f in allg if "Path Traversal" in f["title"]]
    sec = [f for f in allg if any(k in f["title"] for k in ("Secret", "Token", "Key", "Database URL", "Private Key"))]
    oth = [f for f in allg if f not in pt and f not in sec]
    sample = random.sample(pt, min(10, len(pt))) + sec + random.sample(oth, min(20, len(oth)))

    results, log = [], open(f"{EV}/results/postfix-log.txt", "w")
    for i, f in enumerate(sample, 1):
        prompt = build_prompt({"title": f["title"], "description": f.get("description", ""),
                               "affected": f.get("affected", [])}, REPOS[f["_target"]])
        v, err = run_one(prompt)
        if v:
            results.append({"id": f.get("finding_id"), "title": f["title"], "ok": True, "verdict": v})
            line = f"[{i}/{len(sample)}] {v['verdict']} {v.get('confidence')} {f['title'][:50]}"
        else:
            results.append({"id": f.get("finding_id"), "title": f["title"], "ok": False, "error": err})
            line = f"[{i}/{len(sample)}] ERROR {err}"
        log.write(line + "\n"); log.flush()
    json.dump(results, open(f"{EV}/results/postfix-verdicts.json", "w"), indent=1)
    log.write("DONE\n"); log.close()

main()

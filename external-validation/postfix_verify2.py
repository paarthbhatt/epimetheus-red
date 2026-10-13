"""Post-fix precision re-verification — reuses burst_verify's context machinery."""
import json, sys, subprocess, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burst_verify import build_prompt, loc  # proven: handles file-without-line via pattern search
from pathlib import Path

EV = os.path.dirname(os.path.abspath(__file__))
REPOS = {"autogen": Path(f"{EV}/targets/autogen"), "langgraph": Path(f"{EV}/targets/langgraph")}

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

allg = load_all()
# same stratified sample as before: 10 PT, all secrets-family, rest others
import random
random.seed(7)
pt = [f for f in allg if "Path Traversal" in f["title"]]
sec = [f for f in allg if any(k in f["title"] for k in ("Secret", "Token", "Key", "Database URL", "Private Key"))]
oth = [f for f in allg if f not in pt and f not in sec]
sample = random.sample(pt, min(10, len(pt))) + sec + random.sample(oth, min(20, len(oth)))

results, log = [], open(f"{EV}/results/postfix-log.txt", "w")
for i, f in enumerate(sample, 1):
    repo = REPOS[f["_target"]]
    # reuse flatten: loc() reads affected string; build_prompt pattern-searches when no line
    prompt = build_prompt({"title": f["title"], "description": f.get("description", ""),
                           "affected": f.get("affected", [])}, repo)
    try:
        r = subprocess.run(["omnirush", "-c", "-p", prompt], capture_output=True,
                           text=True, timeout=240, cwd=os.path.expanduser("~/omnirush-burst"))
        m = re.search(r"\{.*\}", (r.stdout or "") + (r.stderr or ""), re.DOTALL)
        if not m:
            raise ValueError(f"no JSON | rc={r.returncode}")
        v = json.loads(m.group(0))
        results.append({"id": f.get("finding_id"), "title": f["title"], "ok": True, "verdict": v})
        line = f"[{i}/{len(sample)}] {v.get('verdict')} {v.get('confidence')} {f['title'][:50]}"
    except Exception as e:
        results.append({"id": f.get("finding_id"), "title": f["title"], "ok": False, "error": str(e)[:200]})
        line = f"[{i}/{len(sample)}] ERROR {str(e)[:120]}"
    log.write(line + "\n"); log.flush()
    print(line)

json.dump(results, open(f"{EV}/results/postfix-verdicts.json", "w"), indent=1)
log.write("DONE\n"); log.close()

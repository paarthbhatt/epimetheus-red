import json, subprocess, os, re, time

EV = os.path.dirname(os.path.abspath(__file__))
sample = json.load(open(f"{EV}/results/postfix-sample.json"))
SYSTEM = """You are a security finding verifier. You will receive one scanner finding and the real source code around its reported location. Decide if the finding is a TRUE POSITIVE (exploitable or violates a real security property) or FALSE POSITIVE (placeholder, test fixture, comment, non-attacker-controlled input, by-design pattern, etc).
Rules: be strict — a finding is real only if attacker-relevant in the deployment context implied by the code. If unsure, say false_positive with low confidence. Reply with ONLY a JSON object, no markdown fences, exactly this shape:
{"verdict":"true_positive|false_positive","confidence":0.0-1.0,"reason":"one sentence","adjusted_severity":"critical|high|medium|low|info|none"}"""

results = []
t0 = time.time()
for i, s in enumerate(sample, 1):
    prompt = f"{SYSTEM}\n\nFINDING:\ntitle: {s['title']}\n\nCODE CONTEXT:\n{s['ctx']}"
    try:
        r = subprocess.run(["omnirush", "-c", "-p", prompt], capture_output=True, text=True,
                           timeout=240, cwd=os.path.expanduser("~/omnirush-burst"))
        out = (r.stdout or "") + (r.stderr or "")
        m = re.search(r"\{.*\}", out, re.DOTALL)
        v = json.loads(m.group(0)) if m else None
        results.append({"id": s['id'], "title": s['title'], "target": s['target'],
                        "path": s['path'], "line": s['line'], "ok": v is not None, "verdict": v})
        print(f"[{i}/{len(sample)}] {(v or {}).get('verdict','FAILED')} {(v or {}).get('confidence','')} {s['title'][:40]} {s['path']}:{s['line']}", flush=True)
    except Exception as e:
        results.append({"id": s['id'], "title": s['title'], "ok": False, "error": str(e)})
        print(f"[{i}/{len(sample)}] ERROR {e}", flush=True)
    json.dump(results, open(f"{EV}/results/postfix-verdicts.json","w"), indent=1)

ok = [r for r in results if r.get('ok')]
tp = [r for r in ok if r['verdict']['verdict'] == 'true_positive']
print(f"\nPOST-FIX SAMPLE: {len(ok)}/{len(results)} verified | TRUE POSITIVES: {len(tp)}/{len(ok)}")
for r in tp:
    print("  TP:", r['title'], r['path'], r['line'], '->', r['verdict']['reason'][:100])
print(f"elapsed: {time.time()-t0:.0f}s")

TASK - Make Guardiant deterministic and honest (builds real CLI, no silent fallback, fixes false positives).

PROBLEM: The fallback scanner (a self-described "demo stand-in") is what actually runs by default — the real CLI's dist/ is gitignored and its turbo build fails. The fallback found 1/10 planted vulns, missed all 3 secrets (regexes only match api_key-name + sk- prefix), and raised a HIGH false positive on subprocess.run(["df","-h"]) (constant-arg). The real CLI (built per-package tsc) finds all 3 secrets with 0 false alarms but zero Python code bugs without an LLM. The LLM layer silently consumes ANY provider key in the env (it picked up GEMINI_API_KEY), is non-deterministic (1/5 runs found the vulns, 4/5 rate-limited yet reported "completed successfully"), and duplicates findings.

FIX (in platform/app/adapters/guardiant.py + guardiant_fallback.py + engine build):
1. Build the real Guardiant CLI as part of setup/verification (per-package tsc). If it cannot build, FAIL LOUDLY — never silently substitute the fallback while calling it "Guardiant".
2. Deterministic LLM: explicit provider config (e.g. GUARDIANT_AI_PROVIDER/GUARDIANT_AI_MODEL/GUARDIANT_AI_API_KEY), accessed ONLY when GUARDIANT_ENABLE_AI=1. Do not consume arbitrary env keys. If the LLM call fails or rate-limits, report the scan result as PARTIAL/failed for LLM-dependent rules, never "completed successfully".
3. Deduplicate findings (the real CLI reported each JS vuln twice).
4. Fix the fallback: (a) secret regexes breadth (catch non-sk- secrets by context: password/token/secret/private_key, not just api_key+sk-); (b) the constant-argument subprocess.run(["df","-h"]) false positive (only flag when args embed user input).
5. Add Python code-bug rules (command injection, SQLi, SSRF, pickle, path traversal) so Python isn't secrets-only. evidence_kind="static_analysis" on all Guardiant findings.

REGRESSION TEST: fixture of 10 planted vulns (command injection, SQLi, SSRF, pickle, path traversal, missing admin auth, JS eval/exec + 3 secrets) + 7 safe lookalikes. Assert: 0 false positives on safe files; >= the planted code-bugs caught (plus all 3 secrets once each, no dupes). Report real pytest output.

HARD RULES: Claude runtime, claude-opus-5-5, no kilocode. Branch feat/guardiant-accuracy off current origin/master; no push to master. Incremental commits; timeouts on tsc/turbo. No fabricated metrics/verifications.
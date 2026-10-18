"""Continuation: vulnerable-node leg of the 2026-10-18 AI-mode eval.

The pair runs sequentially; target 1 (damn-vulnerable-MCP-server) completed
and consumed 51 of the 60-call hard verifier budget. This leg runs with the
remaining 9 verifier calls (budget-exhaustion is recorded on unverified
findings; confirmed counts are therefore a LOWER BOUND for this target).
"""
import sys
sys.path.insert(0, '/home/batman/company/intel/epimetheus-red/external-validation')
import asyncio, json, os, time
from run_aimode_eval_20261018 import (run_one, manifest_targets, USAGE, OUT,
                                       BudgetedBackend)

REMAINING = 60 - 51

async def main():
    from app.verify.llm_verifier import HcnsecBackend
    from run_aimode_eval_20261018 import instrument_usage
    hcb = HcnsecBackend()
    instrument_usage(hcb)
    backend = BudgetedBackend(hcb, REMAINING)
    t = [x for x in manifest_targets() if x['name'] == 'vulnerable-node'][0]
    r = await run_one(t, backend)
    r['note'] = ('continuation run; verifier budget-capped at 9 of the 60-call pair '
                 'budget (target 1 used 51); confirmed = lower bound')
    r['verifier_usage'] = dict(USAGE)
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(r, open(OUT / 'vulnerable-node' / 'result.json', 'w'), indent=1, default=str)
    print(json.dumps({k: r.get(k) for k in
                      ('guardiant_mode', 'recall_located', 'recall_confirmed',
                       'seeded_total', 'elapsed_s', 'degraded')}, indent=1))
    print('verifier calls this leg:', backend.calls, USAGE)

asyncio.run(main())

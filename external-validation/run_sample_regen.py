import asyncio, json, sys, os, time
sys.path.insert(0, '/home/batman/company/intel/epimetheus-red/external-validation')
os.chdir('/home/batman/company/intel/epimetheus-red/platform')

import importlib.util
spec = importlib.util.spec_from_file_location('sweep', '/home/batman/company/intel/epimetheus-red/external-validation/run_aimode_sweep.py')
sweep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)

target = next(t for t in sweep.manifest_targets() if t['name'] == 'damn-vulnerable-MCP-server')
t0 = time.time()
r = asyncio.run(sweep.run_one(target))
r['elapsed_s'] = round(time.time() - t0, 1)
out = '/home/batman/company/intel/epimetheus-red/external-validation/results/eval/_sample-regen.json'
json.dump(r, open(out, 'w'), indent=1, default=str)
print(f"recall_any={r.get('recall_any')} confirmed={r.get('recall_confirmed')} elapsed={r['elapsed_s']}s")
print("campaign:", r.get('campaign_id'), "| degraded:", r.get('degraded'))

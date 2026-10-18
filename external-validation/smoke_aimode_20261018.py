"""Smoke: Guardiant CLI AI-mode via adapter contract + HCNSEC base URL."""
import asyncio, json, os, sys, time
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path('/home/batman/company/intel/epimetheus-red')
sys.path.insert(0, str(ROOT / 'platform'))
load_dotenv(ROOT / '.env', override=True)
hc = os.environ.get('HCNSEC_API_KEY', '')
hb = os.environ.get('HCNSEC_BASE_URL', '')
hm = os.environ.get('HCNSEC_MODEL', '') or 'auto'
assert hc and hb, 'missing HCNSEC creds'

os.environ['GUARDIANT_ENABLE_AI'] = '1'
os.environ['GUARDIANT_AI_PROVIDER'] = 'openai'
os.environ['GUARDIANT_AI_API_KEY'] = hc
os.environ['GUARDIANT_AI_MODEL'] = hm
os.environ['GUARDIANT_AI_BASE_URL'] = hb

import logging
logging.disable(logging.CRITICAL)
from app.adapters import guardiant

async def main():
    tgt = {'repo_path': '/tmp/smoke-vuln', 'target': '/tmp/smoke-vuln'}
    t0 = time.time()
    res = await guardiant.scan(tgt)
    print(f'elapsed {time.time()-t0:.0f}s, findings={len(res)}')
    for f in res[:8]:
        print('-', f.severity, '|', f.title[:70], '|', f.affected[:2])
    for f in res:
        if f.context.get('guardiant_llm_status'):
            print('DEGRADED:', f.context.get('guardiant_llm_detail'))
            break

asyncio.run(main())

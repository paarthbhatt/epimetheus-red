"""Fresh Guardiant AI-mode eval (BRIEF-EVAL 2026-10-18).

2 targets, real HCNSEC keys, full lifecycle (scan -> verify), scored against
eval-suite ground truth. Verifier LLM calls hard-capped at 60. Writes per-
target raw JSON + summary to results/eval/aimode-2026-10-18/.
"""
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

USAGE = {'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0, 'calls': 0}

ROOT = Path('/home/batman/company/intel/epimetheus-red')
SUITE = ROOT / 'external-validation' / 'eval-suite'
OUT = ROOT / 'external-validation' / 'results' / 'eval' / 'aimode-2026-10-18'
PLATFORM = str(ROOT / 'platform')
sys.path.insert(0, PLATFORM)

load_dotenv(ROOT / '.env', override=True)
HC_KEY = os.environ.get('HCNSEC_API_KEY', '')
HC_BASE = os.environ.get('HCNSEC_BASE_URL', '')
HC_MODEL = os.environ.get('HCNSEC_MODEL', '') or 'auto'
assert HC_KEY and HC_BASE, 'missing HCNSEC creds in .env'

# Guardiant AI-mode env contract (adapter: app/adapters/guardiant.py)
os.environ['GUARDIANT_ENABLE_AI'] = '1'
os.environ['GUARDIANT_AI_PROVIDER'] = 'openai'
os.environ['GUARDIANT_AI_API_KEY'] = HC_KEY
os.environ['GUARDIANT_AI_MODEL'] = HC_MODEL
os.environ['GUARDIANT_AI_BASE_URL'] = HC_BASE

import logging
logging.disable(logging.CRITICAL)

import contextlib
import io

VERIFY_BUDGET = 60


class BudgetedBackend:
    """Wraps a VerifierBackend; hard-caps total verify() calls. CLI's own
    LLM usage is the scanner's, not the verifier's — this counts verifiers.
    Also accumulates token usage reported by the backend responses."""

    def __init__(self, inner, cap):
        self.inner = inner
        self.cap = cap
        self.calls = 0

    @property
    def name(self):
        return self.inner.name

    @property
    def model(self):
        return self.inner.model

    def verify(self, prompt):
        if self.calls >= self.cap:
            from app.verify.llm_verifier import VerifierError
            raise VerifierError(f'verifier budget exhausted ({self.cap} calls)')
        self.calls += 1
        return self.inner.verify(prompt)


def instrument_usage(backend):
    """Wrap _http_post_json on an HcnsecBackend instance to tally token usage."""
    orig = type(backend)._http_post_json.__func__ if hasattr(type(backend)._http_post_json, '__func__') else type(backend)._http_post_json

    def patched(url, payload, headers, timeout):
        resp = orig(url, payload, headers, timeout)
        try:
            u = resp.get('usage') or {}
            USAGE['calls'] += 1
            for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                USAGE[k] += int(u.get(k) or 0)
        except Exception:
            pass
        return resp

    backend._http_post_json = patched


def manifest_targets():
    manifest = json.load(open(SUITE / 'manifest.json'))
    return [t for t in manifest if t['name'] in ('vulnerable-node', 'damn-vulnerable-MCP-server')]


def load_locations(bundle):
    """(file, line, status, confidence, title) for every finding in bundle."""
    rows = []
    seen = set()

    def add(f, forced_status=None):
        aff = (f.get('affected') or [''])[0]
        m = re.match(r'(.+?):(\d+)$', aff)
        path, line = (m.group(1), int(m.group(2))) if m else (aff, None)
        v = (f.get('context') or {}).get('verification') or {}
        status = forced_status or v.get('status', 'unverified')
        key = (path, line, f.get('title', ''), status)
        if key in seen:
            return
        seen.add(key)
        rows.append((path, line, status, v.get('confidence'), f.get('title', ''), f))

    for f in bundle.get('confirmed_findings', []):
        add(f, 'confirmed')
    attack = bundle.get('stages', {}).get('attack', {})
    for f in attack.get('other_findings', []) or []:
        add(f)
    for f in attack.get('all_findings', []) or []:
        add(f)
    return rows


def score(bundle, target):
    """Seed is HIT if a finding's path matches the seed file with line +/-25
    (BRIEF line tolerance). confirmed = located AND verifier-confirmed."""
    locs = load_locations(bundle)
    hits, misses = [], []
    for bug in target['bug_classes']:
        seed_file, seed_line = bug['file'], bug.get('line')
        matched = None
        for path, line, status, conf, title, _f in locs:
            if seed_file in path or path.endswith(seed_file) or \
               seed_file.split('/')[-1] == (path or '').split('/')[-1]:
                if seed_line is None or line is None or abs(line - seed_line) <= 25:
                    matched = (path, line, status, conf, title)
                    break
        (hits if matched else misses).append(
            {**{k: bug[k] for k in ('class', 'file', 'line')},
             **({'match': matched[:5]} if matched else {})})
    seeded_total = len(target['bug_classes'])
    return {
        'seeded_total': seeded_total,
        'hits': hits,
        'misses': misses,
        'recall_located': len(hits) / seeded_total if seeded_total else 0.0,
        'recall_confirmed': sum(1 for h in hits if h['match'][2] == 'confirmed') / seeded_total if seeded_total else 0.0,
        'locations': locs and [(a, b, c, d, e) for a, b, c, d, e, _ in locs],
    }


async def run_one(target, backend):
    from app.lifecycle import run_lifecycle
    repo = str(SUITE / 'targets' / target['name'])
    out_dir = str(OUT / target['name'])
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        bundle = await run_lifecycle(repo_path=repo, db_path=str(OUT / f'{target["name"]}.db'),
                                     out_dir=out_dir, verify_backend=backend)
    elapsed = time.time() - t0
    result = {
        'target': target['name'],
        'lifecycle_id': bundle.get('lifecycle_id'),
        'campaign_id': bundle.get('campaign_id'),
        'degraded': bundle.get('degraded'),
        'degraded_reasons': bundle.get('degraded_reasons', []),
        'guardiant_mode': (bundle.get('stages', {}).get('attack', {}) or {}).get('guardiant_mode'),
        'verify_stage': (bundle.get('stages', {}).get('verify', {}) or {}),
        'elapsed_s': round(elapsed, 1),
        'verifier_calls_total_so_far': backend.calls,
    }
    result.update(score(bundle, target))
    json.dump(bundle, open(os.path.join(out_dir, 'bundle.json'), 'w'), indent=1, default=str)
    return result


async def main():
    from app.verify.llm_verifier import HcnsecBackend
    hcb = HcnsecBackend()
    instrument_usage(hcb)
    backend = BudgetedBackend(hcb, VERIFY_BUDGET)
    targets = manifest_targets()
    results = []
    deadline = time.time() + 24 * 60  # abort at 24 min with partials
    for t in targets:
        print(f"[{t['name']}] starting...", flush=True)
        try:
            r = await asyncio.wait_for(run_one(t, backend),
                                       timeout=max(60, deadline - time.time()))
        except Exception as e:
            r = {'target': t['name'], 'error': repr(e)}
        results.append(r)
        print(f"[{t['name']}] mode={r.get('guardiant_mode')} located={r.get('recall_located')} "
              f"confirmed={r.get('recall_confirmed')} calls={backend.calls} "
              f"elapsed={r.get('elapsed_s')}s", flush=True)
        json.dump({'results': results, 'verifier_usage': USAGE,
                   'verifier_budget': VERIFY_BUDGET},
                  open(OUT / '_aimode-2026-10-18.json', 'w'), indent=1, default=str)
    total_seeded = sum(r.get('seeded_total', 0) for r in results)
    total_hits = sum(len(r.get('hits', [])) for r in results)
    total_conf = sum(1 for r in results for h in r.get('hits', []) if h['match'][2] == 'confirmed')
    print(f"SWEEP DONE located={total_hits}/{total_seeded} confirmed={total_conf}/{total_seeded} "
          f"verifier_calls={backend.calls}", flush=True)


if __name__ == '__main__':
    asyncio.run(main())

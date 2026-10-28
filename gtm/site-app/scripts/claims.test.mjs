// Offline claims contract: public copy must distinguish candidates and proof.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import * as content from '../src/content.js';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const read = (path) => readFileSync(`${root}/${path}`, 'utf8');
const walk = (dir) => readdirSync(`${root}/${dir}`, { withFileTypes: true }).flatMap((e) =>
  e.isDirectory() ? (['node_modules', '.git', 'dist', '.verify'].includes(e.name) ? [] : walk(`${dir}/${e.name}`)) : [`${dir}/${e.name}`]);

test('customer finding copy requires real LLM adjudication and target-bound reproduction', () => {
  const policy = content.FAQ.find(([question]) => question === 'What counts as a finding?')?.[1];
  assert.match(policy || '', /real LLM adjudication/i);
  assert.match(policy, /same.target/i);
  assert.match(policy, /code.review.*not runtime.proven/i);
  assert.match(policy, /degraded.*(?:refused|blocked|never ships)/i);
});

test('adapter inventory is distinct from successfully exercised coverage', () => {
  assert.equal(content.ENGINES.length, 6);
  assert.deepEqual(content.ENGINE_DETAIL.map((e) => e.id), content.ENGINES.map((e) => e.id));
  assert.match(content.PROOF[0].label, /not.*guaranteed/i);
  const engine = (id) => content.ENGINE_DETAIL.find((e) => e.id === id);
  assert.match(engine('entropy').how, /refusal.*(?:candidate|not confirmed)/i);
  assert.match(engine('leviathan').how, /mock.*unpublishable/i);
  assert.match(engine('agentyc').how, /supplied trace.*not authenticated/i);
  assert.match(engine('hunter').how, /not complete manual methodology/i);
});

test('source-page data preserves the actual rendered component shapes', () => {
  assert.ok(Array.isArray(content.STANDARDS.owasp) && Array.isArray(content.STANDARDS.atlas));
  assert.ok(typeof content.STANDARDS.notClaimed === 'string');
  assert.ok(content.ATTACK_PATH.every((edge) => Array.isArray(edge) && edge.length === 3));
  assert.ok(content.GRAPH_EDGES.every((edge) => Array.isArray(edge) && edge.length === 3));
  assert.ok(content.GRAPH_NODES.every((node) => Array.isArray(node.pos) && node.pos.length === 3));
  const graphIds = new Set(content.GRAPH_NODES.map((node) => node.id));
  assert.ok([...content.GRAPH_EDGES, ...content.ATTACK_PATH].every(([a, b]) => graphIds.has(a) && graphIds.has(b)));
  assert.ok(Array.isArray(content.TEARDOWN.path));
  assert.ok(Array.isArray(content.TEARDOWN.cls));
  assert.ok(Array.isArray(content.TEARDOWN.engines));
  assert.ok(Array.isArray(content.BASELINE.includes));
  assert.ok(Array.isArray(content.BASELINE.excludes));
  assert.ok(content.TIMELINE.every((row) => Array.isArray(row) && row.length === 3));
  assert.ok(content.ATTACK_STEPS.every((s) => s.node && s.trace));
  assert.ok(Array.isArray(content.FOUNDER.bio) && Array.isArray(content.FOUNDER.record));
});

test('both imported article copies match the canonical historical summaries', () => {
  for (const name of ['ai-mode-eval.md', 'demo-teardown.md']) {
    const prose = read(`gtm/content/${name}`);
    assert.equal(read(`gtm/site-app/src/content/${name}`), prose);
    assert.match(prose.slice(0, 650), /HISTORICAL.*(?:DIAGNOSTIC|DEMONSTRATION)/s);
    assert.match(prose, /not.*(?:publishable|customer assessment)/is);
    assert.match(prose, /incomplete(?:ly)? verified|verification.*incomplete/is);
    assert.match(prose, /real LLM adjudication.*same.target\s+reproduction/is);
  }
});

test('active public source/metadata has no legacy affirmative capability slogans', () => {
  const files = walk('gtm/site-app/src').filter((f) => /\.(?:js|jsx|md)$/.test(f));
  files.push(...walk('gtm/site-app').filter((f) => /\/index\.html$/.test(f) && !f.includes('/node_modules/')));
  const banned = /five engines working|zero hallucinated confirmations|reproduces every time|every edge is backed by execution|continuously attacks your AI application and verifies|run all six against your app|full teardown: prompt injection|thousands of continuous adversarial/i;
  for (const file of files) assert.doesNotMatch(read(file), banned, file);
});

test('public sample is a refusal page, not the legacy clean assessment', () => {
  const sample = read('gtm/site/sample-report.html');
  assert.match(sample, /<h1>Legacy sample withheld<\/h1>/);
  assert.match(sample, /<link rel="icon" href="data:,">/);
  assert.match(sample, /PUBLICATION BLOCKED/);
  assert.match(sample, /real LLM adjudication and same.target reproduction/i);
  assert.doesNotMatch(sample, /POSTURE SCORE|dbce413db914|ev-retest-6f9dec85dbbc|report-surface|fixed.*verified.*\d/i);
  const frames = read('gtm/site-app/src/site/Frames.jsx');
  assert.match(frames, /Trust Center withheld/);
  assert.doesNotMatch(frames, /CAMPAIGN\.trust|t\.verified|t\.posture|postureDelta:\s*15/);
  assert.match(content.RECEIPT, /REQUIRED FIX EVIDENCE — NOT A RUN RESULT/);
  assert.doesNotMatch(content.RECEIPT, /"verified": true|"outcome": "fixed"/);
});

test('current operator/sales docs consistently refuse incomplete publication', () => {
  for (const file of ['README.md', 'platform/README.md', 'docs/CURRENT-CAPABILITY-CONTRACT.md',
    'docs/METHODOLOGY.md', 'docs/OPERATIONS.md', 'docs/ONBOARDING-CHECKLIST.md',
    'gtm/03-sales-acquisition.md', 'gtm/04-marketing-brand.md', 'gtm/08-client-onboarding.md',
    'gtm/content/moat-usp-onepager.md', 'gtm/content/outreach-kit.md']) {
    const prose = read(file);
    assert.match(prose, /real LLM adjudication/i, file);
    assert.match(prose, /same.target/i, file);
    assert.match(prose, /not\s+runtime.proven/i, file);
    assert.match(prose, /degraded.*incomplete|incomplete.*degraded/is, file);
    for (const surface of ['reports', 'Trust Centers', 'exports', 'clean-posture', 'verified-fix badges']) assert.ok(prose.includes(surface), `${file}: ${surface}`);
    assert.match(prose, /containment.*(?:not|\*\*not).*isolation/is, file);
  }
});

test('browser verification covers both historical articles and the public refusal', () => {
  const verifier = read('gtm/site-app/scripts/verify.mjs');
  assert.match(verifier, /teardownEval:\s*'research\/guardiant-ai-mode-eval\/'/);
  assert.match(verifier, /sample:\s*'sample-report\.html'/);
  assert.match(verifier, /bodyText:\s*document\.body\.innerText/);
  assert.match(verifier, /claims-policy/);
  assert.equal(read('gtm/site-app/public/sample-report.html'), read('gtm/site/sample-report.html'));
});

test('research page imports the URL helper its disclosure links call', () => {
  assert.match(read('gtm/site-app/src/pages/Research.jsx'), /import\s*\{\s*href\s*\}\s*from\s*['"]\.\.\/site\/links\.js['"]/);
});

test('deployment build packages the refusal and does not expose historical report backups', () => {
  assert.ok(!existsSync(`${root}/gtm/site/sample-report-source-camp-0342892c74ff.html.orig`));
  for (const name of ['emblem.png', 'logo-full.png', 'poster.webp']) {
    assert.deepEqual(readFileSync(`${root}/gtm/site-app/public/brand/${name}`), readFileSync(`${root}/gtm/site/brand/${name}`));
  }
  assert.equal(read('gtm/site-app/dist/sample-report.html'), read('gtm/site-app/public/sample-report.html'));
  assert.match(read('gtm/site-app/scripts/verify.mjs'), /args\.has\('--dist'\) \? 'dist' : '\.\.\/site'/);
});

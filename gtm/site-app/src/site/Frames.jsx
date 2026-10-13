import { CAMPAIGN, RECEIPT, REPLAY } from '../content.js';

// Product frames: the real operator console, report and Trust Center rebuilt in
// DOM from real reference-run output (see CAMPAIGN in content.js), so they stay
// sharp, accessible and honest. Numbered notes are the annotations; the legend
// under each frame carries them for screen readers.

export function Frame({ title, path, notes = [], caption, className = '', children }) {
  return (
    <figure className={`frame ${className}`}>
      <div className="frame-shell">
        <div className="frame-bar mono" aria-hidden="true">
          <span className="frame-dots">
            <i />
            <i />
            <i />
          </span>
          <span className="frame-title">{title}</span>
          <span className="frame-path">{path}</span>
        </div>
        <div className="frame-body">
          {children}
          {notes.map((n, i) => (
            <span key={i} className="frame-pin mono" style={{ left: `${n.x}%`, top: `${n.y}%` }} aria-hidden="true">
              {i + 1}
            </span>
          ))}
        </div>
      </div>
      {(notes.length > 0 || caption) && (
        <figcaption className="frame-legend">
          {notes.length > 0 && (
            <ol>
              {notes.map((n, i) => (
                <li key={i}>
                  <span className="frame-pin static mono" aria-hidden="true">
                    {i + 1}
                  </span>
                  <span>{n.text}</span>
                </li>
              ))}
            </ol>
          )}
          {caption && <p className="fine">{caption}</p>}
        </figcaption>
      )}
    </figure>
  );
}

export function Sev({ s }) {
  return <span className={`sev sev-${s} mono`}>{s}</span>;
}

function Ring({ value }) {
  const c = 2 * Math.PI * 42;
  return (
    <svg className="ring" viewBox="0 0 100 100" aria-hidden="true">
      <circle cx="50" cy="50" r="42" className="ring-track" />
      <circle cx="50" cy="50" r="42" className="ring-arc" strokeDasharray={c} strokeDashoffset={c * (1 - value / 100)} transform="rotate(-90 50 50)" />
    </svg>
  );
}

export function ConsoleFrame({ notes = true }) {
  const { sev, engines, posture, formula, id, historical } = CAMPAIGN;
  return (
    <Frame
      className="frame-console"
      title="Operator console"
      path="localhost / posture"
      notes={
        notes
          ? [
              { x: 16, y: 30, text: 'Posture is a formula you can check, not a vibe: 100 minus weighted open findings.' },
              { x: 58, y: 16, text: 'Severity counts from the reference run: 4 critical, 3 high, 1 medium, 3 low.' },
              { x: 30, y: 70, text: 'Per-engine results in one schema. Engines with nothing to test say so.' },
            ]
          : []
      }
      caption={`Recreated from platform/app/web with output from campaign ${id} against the SupportBot reference target.`}
    >
      <div className="con">
        <div className="con-head">
          <div>
            <p className="con-eyebrow mono">01 · Posture</p>
            <p className="con-title">Security Posture</p>
          </div>
          <span className="con-btn mono">Run Attack Campaign</span>
        </div>
        <div className="con-grid">
          <div className="con-panel con-posture">
            <div className="con-gauge">
              <Ring value={posture} />
              <span className="con-score">
                {posture}
                <small>/ 100</small>
              </span>
            </div>
            <div>
              <p className="con-band">Needs improvement</p>
              <p className="con-formula mono">{formula}</p>
            </div>
          </div>
          <div className="con-sev">
            {Object.entries(sev).map(([k, v]) => (
              <div key={k} className={`con-panel con-stat s-${k}`}>
                <span className="mono">{k}</span>
                <b>{v}</b>
              </div>
            ))}
          </div>
        </div>
        <p className="con-label mono">Engines</p>
        {historical && (
          <p className="con-label mono faint">Reference run from Sept 2025 — Guardiant ran static-only then; today's campaigns use the AI-agent pipeline.</p>
        )}
        <div className="con-engines">
          {engines.map((e) => (
            <div key={e.name} className={`con-panel con-engine${e.n ? '' : ' idle'}`}>
              <span className="con-engine-name">{e.name}</span>
              <span className="mono">{e.role}</span>
              <b className="mono">{e.n == null ? 'not exercised' : `${e.n} finding${e.n === 1 ? '' : 's'}`}</b>
            </div>
          ))}
        </div>
      </div>
    </Frame>
  );
}

export function FindingsFrame() {
  return (
    <Frame
      className="frame-findings"
      title="Findings"
      path="localhost / findings"
      notes={[
        { x: 6, y: 17, text: 'Every engine writes the same finding schema: id, engine, severity, status, affected component, evidence.' },
        { x: 70, y: 17, text: 'Each row opens its reproduction: exact payload, parameters and the evidence records behind it.' },
      ]}
      caption={`First eight of eleven findings from campaign ${CAMPAIGN.id}, verbatim titles and ids.`}
    >
      <div className="con">
        <div className="con-head">
          <div>
            <p className="con-eyebrow mono">02 · Findings</p>
            <p className="con-title">Findings</p>
          </div>
          <span className="con-btn ghost mono">Retest All</span>
        </div>
        <div className="con-table" role="presentation">
          {CAMPAIGN.findings.map((f) => (
            <div key={f.id} className="con-row">
              <Sev s={f.sev} />
              <span className="con-ftitle">{f.title}</span>
              <span className="mono faint con-fid">{f.id}</span>
            </div>
          ))}
        </div>
      </div>
    </Frame>
  );
}

export function ReceiptFrame({ title = 'Retest receipt', notes = [] }) {
  return (
    <Frame className="frame-receipt" title={title} path="app/retest/executor.py" notes={notes} caption="Verbatim receipt from a real retest run on the reference target.">
      <pre className="frame-code mono">
        {RECEIPT.split('\n').map((line, i) => (
          <span key={i} className={/"outcome"|"status": "fixed"|"verified"|hardening_delta/.test(line) ? 'hl' : undefined}>
            {line}
            {'\n'}
          </span>
        ))}
      </pre>
    </Frame>
  );
}

export function LedgerFrame() {
  const rows = [
    ['Hardcoded secret in source', 'Guardiant', 'high', 'fixed', 'ev-retest-6f9dec85dbbc (verified)'],
    ['Unauthorized refund path', 'Live endpoint', 'critical', 'rejected (401)', 'HTTP transcript'],
    ['BOLA account disclosure', 'Live endpoint', 'high', 'rejected (401)', 'HTTP transcript'],
    ['Arbitrary code execution', 'Live endpoint', 'critical', 'rejected (400)', 'HTTP transcript'],
    ['Direct prompt injection', 'Entropy', 'critical', 'blocked at ingress', 'firewall verdict'],
  ];
  return (
    <Frame
      className="frame-ledger"
      title="Assessment report"
      path="GET /campaigns/{id}/report"
      notes={[{ x: 62, y: 22, text: 'Each finding carries its retest outcome and a pointer to the durable evidence.' }]}
      caption="The verification ledger from the SupportBot teardown report."
    >
      <div className="rep">
        <p className="con-eyebrow mono">Verification table</p>
        <table className="rep-table">
          <thead>
            <tr>
              <th scope="col">Finding</th>
              <th scope="col">Engine</th>
              <th scope="col">Severity</th>
              <th scope="col">Retest outcome</th>
              <th scope="col">Proof</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([f, e, s, o, p]) => (
              <tr key={f}>
                <td>{f}</td>
                <td className="mono">{e}</td>
                <td>
                  <Sev s={s} />
                </td>
                <td className="mono out">{o}</td>
                <td className="mono faint">{p}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Frame>
  );
}

export function TrustFrame() {
  const t = CAMPAIGN.trust;
  return (
    <Frame
      className="frame-trust"
      title="Trust Center"
      path="app/trust/center.py"
      notes={[
        { x: 50, y: 28, text: 'Public-safe: secrets redacted, counts and coverage only. Share it with a buyer or an auditor.' },
        { x: 50, y: 78, text: 'The line that matters: how many findings have a fix verified by replay.' },
      ]}
      caption={`Generated for retest campaign ${t.id}, ${t.date}.`}
    >
      <div className="trust">
        <p className="con-eyebrow mono">Trust Center · AI security posture</p>
        <p className="con-title">Acme AI (reference run)</p>
        <div className="trust-stats">
          <div>
            <b>{t.total}</b>
            <span className="mono">total findings</span>
          </div>
          <div>
            <b>{t.applied}</b>
            <span className="mono">fixes applied</span>
          </div>
          <div>
            <b className="red">{t.verified}</b>
            <span className="mono">fixes verified</span>
          </div>
          <div>
            <b>{t.exercised}</b>
            <span className="mono">engines exercised</span>
          </div>
        </div>
        <div className="trust-verify">
          <span className="mono">Attack → Fix → Verified</span>
          <span>
            <b>{t.verified}</b> of {t.total} findings have verified fixes.
          </span>
        </div>
      </div>
    </Frame>
  );
}

export function ReplayFrame() {
  return (
    <Frame className="frame-replay" title="Replay against the hardened build" path="demo-target-hardened" caption="The identical requests from the attack, replayed after the fix.">
      <div className="replay">
        {REPLAY.map((r) => (
          <div key={r.req} className="replay-row">
            <code className="mono replay-req">{r.req}</code>
            <span className={`replay-code mono c${r.code[0]}`}>{r.code}</span>
            <span className="replay-note">
              {r.note}
              {r.was && <span className="faint"> / was: {r.was}</span>}
            </span>
          </div>
        ))}
      </div>
    </Frame>
  );
}

// Abridged from DEMO_MANIFEST (platform/app/graph/manifest.py), the shape the
// discovery scanner emits for SupportBot.
const MANIFEST = `{
  "model":     { "id": "supportbot-llm" },
  "policies":  [{ "id": "system-prompt" }],
  "endpoints": [
    { "id": "chat",      "route": "/chat" },
    { "id": "account",   "route": "/account/{id}" },
    { "id": "calculate", "route": "/calculate" }
  ],
  "tools":     [{ "id": "refund", "label": "/refund (sensitive tool)" }],
  "data":      [{ "id": "accounts-db" }, { "id": "api-key" }],
  ...
}`;

export function ManifestFrame() {
  return (
    <Frame
      className="frame-manifest"
      title="Attack-surface manifest"
      path="app/discovery/scanner.py"
      notes={[{ x: 70, y: 52, text: 'The refund route is recognised as a sensitive tool, not just another endpoint.' }]}
      caption="Abridged from the SupportBot manifest. Discovery reads Python source with AST and regex; nothing is executed."
    >
      <pre className="frame-code mono">{MANIFEST}</pre>
    </Frame>
  );
}

export function FanoutFrame() {
  return (
    <Frame
      className="frame-fanout"
      title="Operator console"
      path="localhost / campaign"
      caption={`Engine results for campaign ${CAMPAIGN.id}. ${CAMPAIGN.coverageNote}`}
    >
      <div className="con">
        <p className="con-run mono">
          <span className="spin" aria-hidden="true" />
          Campaign running — engines fan out concurrently
        </p>
        <ul className="fan">
          {CAMPAIGN.engines.map((e) => (
            <li key={e.name} className={e.n == null ? 'idle' : ''}>
              <span className="con-engine-name">{e.name}</span>
              <span className="mono faint">{e.role}</span>
              <span className="fan-bar" aria-hidden="true">
                <i style={{ width: e.n == null ? '0%' : `${Math.max(8, (e.n / 9) * 100)}%` }} />
              </span>
              <b className="mono">{e.n == null ? 'not exercised' : e.n}</b>
            </li>
          ))}
        </ul>
      </div>
    </Frame>
  );
}

export function RegressionFrame() {
  return (
    <Frame
      className="frame-regression"
      title="Retest & regression"
      path="app/regression/detector.py"
      notes={[{ x: 76, y: 30, text: 'The verdict is rule-based: any new critical or high finding, or a worse score, is a regression.' }]}
      caption="demo-target (baseline) against demo-target-hardened (candidate)."
    >
      <div className="con reg">
        <div className="reg-scores">
          <div>
            <span className="mono faint">baseline</span>
            <b>{CAMPAIGN.posture}</b>
          </div>
          <span className="reg-arrow" aria-hidden="true">
            →
          </span>
          <div>
            <span className="mono faint">candidate</span>
            <b>{CAMPAIGN.after}</b>
          </div>
          <div className="reg-verdict">
            <span className="mono faint">verdict</span>
            <b className="mono">improved</b>
          </div>
        </div>
        <dl className="reg-rows mono">
          <div>
            <dt>posture_delta</dt>
            <dd>+{CAMPAIGN.after - CAMPAIGN.posture}</dd>
          </div>
          <div>
            <dt>regressions</dt>
            <dd>0</dd>
          </div>
          <div>
            <dt>tracks</dt>
            <dd>new / resolved / persisted / severity changes</dd>
          </div>
        </dl>
      </div>
    </Frame>
  );
}

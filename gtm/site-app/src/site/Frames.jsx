import { CAMPAIGN, MANIFEST, RECEIPT } from '../content.js';

// Public tour frames show evidence requirements or labelled historical context.
// They never render the unqualified legacy report/posture/verified-fix metrics.
export function Frame({ title, path, children, notes = [], caption, className = '', kind = 'policy' }) {
  return (
    <figure className={`frame ${className}`}>
      <div className="frame-bar mono">
        <span className="frame-lights" aria-hidden="true"><i /><i /><i /></span>
        <span className="frame-name">{title}</span>
        {path && <span className="frame-path">{path}</span>}
      </div>
      <div className="frame-body">
        <p className="fine frame-boundary">
          {kind === 'historical'
            ? 'Historical demonstration — not a customer assessment or current verified-fix proof.'
            : 'Evidence requirements — not a live run result or publication attestation.'}
        </p>
        {children}
        {notes.length > 0 && (
          <div className="frame-annotations" aria-hidden="true">
            {notes.map((n, i) => <span key={i} className="ann" style={{ '--x': `${n.x}%`, '--y': `${n.y}%` }}><b className="mono">{i + 1}</b><span>{n.text}</span></span>)}
          </div>
        )}
      </div>
      {caption && <figcaption className="frame-caption mono">{caption}</figcaption>}
      {notes.length > 0 && <ol className="frame-notes">{notes.map((n, i) => <li key={i}><span className="mono">{i + 1}</span>{n.text}</li>)}</ol>}
    </figure>
  );
}

export function Sev({ s }) { return <span className={`sev sev-${s} mono`}>{s}</span>; }
export function Status({ s }) { return <span className={`con-status mono st-${s}`}>{s.replaceAll('_', ' ')}</span>; }

export function ConsoleFrame({ annotated = false }) {
  return (
    <Frame className="frame-console" title="Operator diagnostics" path="historical / SupportBot" kind="historical"
      notes={annotated ? [{ x: 58, y: 16, text: 'Raw detector output is not an eligible customer finding or clean-posture score.' }] : []}
      caption={`Historical SupportBot diagnostic context. ${CAMPAIGN.coverageNote}`}>
      <div className="console">
        <header className="con-head"><b>SupportBot diagnostic illustration</b><span className="mono faint">publication blocked</span></header>
        <div className="con-overview">
          <div className="con-score"><b>—</b><span className="mono">posture withheld</span></div>
          <div className="con-kpis">
            <div><b>Historical</b><span className="mono faint">deterministic-stub target</span></div>
            <div><b>Not asserted</b><span className="mono faint">real LLM + target reproduction</span></div>
            <div><b>Blocked</b><span className="mono faint">report / export / fix badges</span></div>
          </div>
        </div>
        <p className="fine">An available adapter or completed-looking screen does not establish successful execution. Incomplete verification stays operator-only.</p>
      </div>
    </Frame>
  );
}

export function FindingsFrame() {
  return (
    <Frame className="frame-findings" title="Customer evidence tiers" path="app/claims.py" caption="Required classification, not the legacy candidate list.">
      <div className="console">
        <header className="con-head"><b>Eligibility before totals</b><span className="mono faint">no live finding asserted</span></header>
        <div className="con-table" role="presentation">
          <div className="con-row"><span>Confirmed vulnerability</span><span>real LLM adjudication</span><span>same-target harmful behavior reproduced</span></div>
          <div className="con-row"><span>Code-review confirmed</span><span>not runtime-proven</span><span>real LLM + source anchor + target identity</span></div>
          <div className="con-row"><span>Candidate / posture</span><span>operator-only</span><span>no confirmed total or clean-posture claim</span></div>
        </div>
        <p className="fine">A degraded or incompletely verified campaign blocks every customer publication surface; a tier label alone cannot waive the gate.</p>
      </div>
    </Frame>
  );
}

export function ReceiptFrame({ title = 'Required verified-fix evidence', notes = [] }) {
  return (
    <Frame className="frame-receipt" title={title} path="app/retest/executor.py" notes={notes} caption="Requirements only. The old scanner-disappearance receipt is withheld as current proof.">
      <pre className="frame-code mono">{RECEIPT}</pre>
    </Frame>
  );
}

export function LedgerFrame() {
  return (
    <Frame className="frame-ledger" title="Publication gate" path="app/report/generator.py" caption="Required evidence ledger; no historical fixed count is published.">
      <div className="ledger">
        <p className="fine">Customer output is blocked unless the persisted run explicitly permits publication and the evidence supports every claim.</p>
        <div className="ledger-table" role="table" aria-label="Required publication evidence">
          <div className="ledger-row ledger-th" role="row"><span>Requirement</span><span>Needed evidence</span><span>Failure outcome</span></div>
          <div className="ledger-row" role="row"><span>Complete requested scope</span><span>successful real engine/model work</span><span>blocked if degraded/incomplete</span></div>
          <div className="ledger-row" role="row"><span>Confirmed vulnerability</span><span>real LLM + same-target reproduction</span><span>candidate until established</span></div>
          <div className="ledger-row" role="row"><span>Verified fix</span><span>eligible baseline + changed same-target replay</span><span>unavailable/inconclusive on failure</span></div>
        </div>
      </div>
    </Frame>
  );
}

export function TrustFrame() {
  return (
    <Frame className="frame-trust" title="Trust Center withheld" path="app/trust/center.py" caption="Legacy sample eligibility cannot be established. No public posture or verified-fix metrics.">
      <div className="trust">
        <p className="mono faint">PUBLICATION BLOCKED</p>
        <h3>Incomplete verification is not assurance.</h3>
        <p>Degraded or incompletely verified runs cannot expose a Trust Center, customer report, export, clean-posture claim or verified-fix badge.</p>
        <p className="fine">Redaction, a legacy status flag and a coverage disclaimer do not substitute for real LLM adjudication, same-target reproduction and a complete positive run attestation.</p>
      </div>
    </Frame>
  );
}

export function ReplayFrame() {
  return (
    <Frame className="frame-replay" title="Historical direct-HTTP replay notes" path="SupportBot stub demo" kind="historical" caption="Old demo notes, not a new run or evidence that a real model called the refund tool.">
      <pre className="frame-code mono">{`Historical notes record these individual requests:
POST /chat       → 400 for the tested injection string
POST /refund     → 401 for the unauthenticated request
GET /account/1   → 401 for the unauthenticated request
POST /calculate  → 400 for the tested dangerous expression

These observations do not establish universal authorization,
real-model exploitation or a currently eligible verified fix.`}</pre>
    </Frame>
  );
}

export function ManifestFrame() {
  return <Frame className="frame-manifest" title="Historical surface manifest" path="app/discovery/scanner.py" kind="historical" caption="Declared/discovered relationships are not executed exploit edges."><pre className="frame-code mono">{MANIFEST}</pre></Frame>;
}

export function FanoutFrame() {
  return (
    <Frame className="frame-fanout" title="Applicable engine execution" path="app/campaign/runner.py" caption="Adapter availability is not coverage or a successful run.">
      <div className="console">
        <header className="con-head"><b>Target-specific routing</b><span className="mono faint">no live run asserted</span></header>
        <p>Run only applicable integrations, retaining actual execution, target identity, model/verification evidence and failures.</p>
        <p>Not applicable needs a scope reason. A requested engine that failed is degraded, not a clean skip. Static fallback, offline/mock judges and self-reported traces do not establish customer confirmation.</p>
      </div>
    </Frame>
  );
}

export function RegressionFrame() {
  return (
    <Frame className="frame-regression" title="Comparable-target regression evidence" path="app/regression/detector.py" caption="Historical posture deltas are withheld as current fix proof.">
      <div className="regression">
        <h3>No improvement or verified-fix claim is asserted.</h3>
        <p>Compare equivalent project/target identities and recorded states. A disappeared detector hit or changed posture score does not prove the original exploit is blocked.</p>
        <p className="fine">A verified fix requires an eligible baseline plus successful original-exploit replay on the changed same target. Wrong targets, unchanged source, failed scans and timeouts are not fixed. Scheduling and alerts require external operator setup.</p>
      </div>
    </Frame>
  );
}

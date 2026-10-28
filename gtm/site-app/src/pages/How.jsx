import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import CtaBand from '../site/CtaBand.jsx';
import Reveal from '../sections/Reveal.jsx';
import AttackGraph2D from '../site/AttackGraph2D.jsx';
import AttackWalk from '../site/AttackWalk.jsx';
import { FanoutFrame, FindingsFrame, Frame, ManifestFrame, ReceiptFrame, RegressionFrame, TrustFrame } from '../site/Frames.jsx';
import { CONTACT, CTA_LABEL, GRAPH_CHAIN, LIFECYCLE } from '../content.js';

const STAGE_FRAMES = {
  Discover: <ManifestFrame />,
  Attack: <FanoutFrame />,
  Verify: <FindingsFrame />,
  Prove: <TrustFrame />,
  Watch: <RegressionFrame />,
};

// Evidence-field requirements, deliberately not fabricated run output or a patch.
const REQUIRED_REPRO = `REQUIRED EXPLOIT EVIDENCE — NOT A RUN RESULT
captured_input: original exploit input
scope_and_principal: authorized action boundary
target_identity: project / source revision / endpoint
observed_harm: captured behavior, not a heuristic label
real_llm_adjudication: successful verdict on retained evidence
campaign_completeness: positive attestation required`;

const REQUIRED_CHANGE = `REQUIRED REMEDIATION REVIEW — NOT AN APPLIED DIFF
review the root cause and propose an operator-approved change
validate the actual principal, tool allowlist and object boundary
record the changed same-target source/build/configuration
replay the original exploit through the claimed attack path
check harmful behavior is absent without treating errors as fixes
retain input, output, execution identity and eligibility evidence`;

const FIX_LOOP = [
  { step: 'Attack', title: 'Capture the claimed harm', body: 'Retain the original scoped input, actual principal and execution path. The historical SupportBot stub and separate direct HTTP requests do not establish a real-model tool exploit chain.', art: <Code label="Exploit evidence requirements" text={REQUIRED_REPRO} /> },
  { step: 'Reproduce', title: 'Same-target behavior, not a detector label', body: 'Real LLM adjudication plus same-target reproduction is required for a customer confirmed vulnerability. A policy classification, non-refusal, preloaded trace or discovered graph edge is insufficient.', art: <FindingsFrame /> },
  { step: 'Review', title: 'Review and approve a root-cause change', body: 'Remediation guidance may be included; no automatic PR, sandbox-applied patch or universal fix is promised. Real identity and action-boundary validation must not be replaced by a header-prefix check.', art: <Code label="Remediation review requirements" text={REQUIRED_CHANGE} /> },
  { step: 'Retest', title: 'Compare a changed same-target build', body: 'Require eligible baseline evidence, recorded changed state and successful original-exploit replay. Legacy direct-HTTP refusals and vanished source hits alone do not establish a current verified fix.', art: <ReceiptFrame /> },
  { step: 'Publish', title: 'Refuse incomplete customer assurance', body: 'A complete positive campaign attestation is required. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges.', art: <TrustFrame /> },
];

function Code({ label, text }) {
  return (
    <Frame title={label} path="evidence requirements — not execution output">
      <pre className="frame-code mono" tabIndex={0}>{text}</pre>
    </Frame>
  );
}

export default function How() {
  return (
    <Layout>
      <PageHero
        label="How it works"
        title="Discover. Attack. Verify. Prove. Watch."
        lede="Scoped assessment stages and required evidence boundaries, not an attestation that every current path has passed acceptance. Historical illustrations are not publishable customer output."
      >
        <a className="btn" href={CONTACT}>
          {CTA_LABEL}
        </a>
        <a className="textlink" href="#graph">
          Jump to the attack path
        </a>
      </PageHero>

      <section className="stages" aria-label="Lifecycle stages">
        {LIFECYCLE.map((s, i) => (
          <article key={s.verb} id={s.verb.toLowerCase()} className="stage-row" aria-labelledby={`st-${i}`}>
            <div className="wrap stage-grid">
              <div className="stage-copy">
                <p className="stage-n mono">
                  <span>0{i + 1}</span> / 05
                </p>
                <h2 id={`st-${i}`} className="stage-verb">
                  {s.verb}
                </h2>
                <p className="stage-line">{s.line}</p>
                <p className="dim">{s.body}</p>
                <p className="engine-src mono">platform/{s.module}</p>
              </div>
              <Reveal className="stage-art">{STAGE_FRAMES[s.verb]}</Reveal>
            </div>
          </article>
        ))}
      </section>

      <section className="section fixloop" aria-labelledby="fixloop-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">//</span> Required evidence and fix loop
              </Reveal>
              <Reveal as="h2" i={1} id="fixloop-title">
                Capture. Adjudicate. Review. Retest. Gate.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              The historical SupportBot used a deterministic stub and separate direct HTTP calls. It did not establish a
              real-model prompt-to-tool exploit chain or current verified-fix proof. These panels show the required evidence instead.
            </Reveal>
          </div>
          <ol className="fixloop-list">
            {FIX_LOOP.map((f, i) => (
              <li key={f.step} className="fixloop-item">
                <div className="fixloop-copy">
                  <p className="fixloop-step mono">
                    <span className="label-n">0{i + 1}</span> {f.step}
                  </p>
                  <h3>{f.title}</h3>
                  <p className="dim">{f.body}</p>
                </div>
                <Reveal className="fixloop-art">{f.art}</Reveal>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="graph" className="section graph-page" aria-labelledby="graphp-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">//</span> The security graph
              </Reveal>
              <Reveal as="h2" i={1} id="graphp-title">
                Potential relations, not an asserted exploit chain.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              Discovery can suggest policy, model, tool and data relations. Do not assert a causal exploit chain without
              captured execution and principal-boundary evidence. A separate direct HTTP request is not proof that
              a model called the refund tool. Graph connectivity alone is not runtime exploitation.
            </Reveal>
          </div>
          <AttackWalk />
          <AttackGraph2D />
          <p className="chain mono graph-chain" aria-label="Graph node types">
            {GRAPH_CHAIN.join('  /  ')}
          </p>
        </div>
      </section>

      <CtaBand title="Agree an authorized scope and evidence contract." />
    </Layout>
  );
}

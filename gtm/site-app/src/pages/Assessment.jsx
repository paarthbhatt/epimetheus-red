import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import Reveal from '../sections/Reveal.jsx';
import Icon from '../site/Icon.jsx';
import Accent from '../site/Accent.jsx';
import { BASELINE, CONTACT, CTA_LABEL, FAQ, TIMELINE } from '../content.js';
import { href } from '../site/links.js';

function Offer() {
  return (
    <div className="offer chamfer">
      <p className="mono faint">{BASELINE.offer}</p>
      <p className="offer-commercial">
        <span className="mono">{BASELINE.commercial}</span>
      </p>
      <p className="offer-turn mono">{BASELINE.turnaround}</p>
      <a className="btn" href={CONTACT}>
        {CTA_LABEL}
      </a>
      <p className="fine">Reply with your scope. No meeting required to start.</p>
    </div>
  );
}

export default function Assessment() {
  return (
    <Layout>
      <PageHero
        label="Assessment"
        title="Start with a scoped, evidence-bound assessment."
        lede="Agree applicable integrations, authorization and verification requirements first. We do not guarantee a finding or fix; only complete real LLM adjudication, same-target reproduction and a positive campaign gate permit customer output."
        aside={<Offer />}
      />

      <section className="section" aria-labelledby="includes-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">01</span> What is included
            </Reveal>
            <Reveal as="h2" i={1} id="includes-title">
              The baseline, line by line.
            </Reveal>
            <Reveal as="p" i={2} className="lede">
              Evidence-bound retest can be scoped with the assessment. It is conditional on an eligible baseline,
              a recorded changed same-target state and completed original-exploit replay, not a guaranteed fixed badge.
            </Reveal>
          </div>
          <div>
            <Reveal as="ul" className="ticks big">
              {BASELINE.includes.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </Reveal>
            <Reveal i={1} className="excludes">
              <p className="mini-h">Explicitly excluded</p>
              <ul>
                {BASELINE.excludes.map((x) => (
                  <li key={x}>
                    <Icon name="cross" size={14} />
                    {x}
                  </li>
                ))}
              </ul>
            </Reveal>
          </div>
        </div>
      </section>

      <section className="section timeline-sec" aria-labelledby="timeline-title">
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">02</span> Agreed testing window and dependencies
          </Reveal>
          <Reveal as="h2" i={1} id="timeline-title">
            From agreed scope to eligible evidence — or a blocker.
          </Reveal>
          <ol className="timeline">
            {TIMELINE.map(([d, t, b], i) => (
              <Reveal as="li" key={d} i={i}>
                <span className="mono tl-day">{d}</span>
                <span className="tl-title">{t}</span>
                <span className="dim tl-body">{b}</span>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>

      <section className="section" aria-labelledby="scope-title">
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">03</span> After the baseline
          </Reveal>
          <Reveal as="h2" i={1} id="scope-title">
            Scope follows the surface.
          </Reveal>
          <Reveal as="p" i={2} className="lede">
            Every engagement is shaped around the application, authorization boundaries and evidence needed to make a
            decision. We confirm the target, deliverables and timing in writing before work begins; there are no
            preset scopes to force onto a real attack surface.
          </Reveal>
        </div>
      </section>

      <section className="section" aria-labelledby="faq-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">04</span> Questions
            </Reveal>
            <Reveal as="h2" i={1} id="faq-title">
              Straight answers.
            </Reveal>
          </div>
          <div className="faq">
            {FAQ.map(([q, a]) => (
              <details key={q}>
                <summary>{q}</summary>
                <p className="dim">{a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="cta-band" aria-labelledby="final-title">
        <div className="wrap cta-band-inner chamfer">
          <Accent scene="signal" className="accent-signal" />
          <div>
            <h2 id="final-title">Send us a repository and a staging URL.</h2>
            <p className="lede">We reply with a one-page scope. If it is not a fit, we say so.</p>
          </div>
          <div className="cta-row">
            <a className="btn" href={CONTACT}>
              {CTA_LABEL}
            </a>
            <a className="textlink" href={href('sample-report.html')}>
              Why the legacy sample is withheld
            </a>
          </div>
        </div>
      </section>
    </Layout>
  );
}

import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import Reveal from '../sections/Reveal.jsx';
import Icon from '../site/Icon.jsx';
import Accent from '../site/Accent.jsx';
import { BASELINE, CONTACT, CTA_LABEL, FAQ, TIERS, TIMELINE } from '../content.js';
import { href } from '../site/links.js';

function Offer() {
  return (
    <div className="offer chamfer">
      <p className="mono faint">{BASELINE.offer}</p>
      <p className="offer-price">
        {BASELINE.price}
        <span className="mono">{BASELINE.unit}</span>
      </p>
      <p className="offer-standard">{BASELINE.standard}</p>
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
        title="Start with one verified finding."
        lede="We sell the assessment first and the platform second. A fixed-scope baseline on your AI application: five engines, real reproduction, and a retest that shows whether your fix actually closed the path. Our first five clients get it at a founding design-partner rate."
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
              Fix verification ships inside the baseline, not as a premium extra. It is the part scanners skip.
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
            <span className="label-n">02</span> Ten business days
          </Reveal>
          <Reveal as="h2" i={1} id="timeline-title">
            From SOW to verified fix.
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

      <section className="section" aria-labelledby="tiers-title">
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">03</span> After the baseline
          </Reveal>
          <Reveal as="h2" i={1} id="tiers-title">
            Priced by stage, not by seat.
          </Reveal>
          <div className="tiers">
            {TIERS.map((t, i) => (
              <Reveal as="article" key={t.name} i={i} className={`tier${t.featured ? ' featured' : ''}`}>
                <div className="tier-inner">
                  <h3>{t.name}</h3>
                  <p className="tier-price">{t.price}</p>
                  <p className="mono tier-note">{t.note}</p>
                  <p className="dim">{t.body}</p>
                  {t.partner && <p className="tier-partner mono">{t.partner}</p>}
                </div>
              </Reveal>
            ))}
          </div>
          <Reveal as="p" className="fine tiers-fine">
            Prices beyond the baseline are quoted per scope. We would rather quote your real surface than print a number
            that does not fit it.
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
              See a sample report first
            </a>
          </div>
        </div>
      </section>
    </Layout>
  );
}

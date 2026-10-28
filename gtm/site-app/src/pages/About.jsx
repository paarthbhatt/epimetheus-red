import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import CtaBand from '../site/CtaBand.jsx';
import Reveal from '../sections/Reveal.jsx';
import Icon from '../site/Icon.jsx';
import { FOUNDER, ROADMAP, SHIPPED } from '../content.js';
import { href } from '../site/links.js';

const PRINCIPLES = [
  ['Evidence over assertion', 'Candidates may be logged. Customer confirmation requires real LLM adjudication and same-target reproduction; code-review evidence is separately not runtime-proven.'],
  ['Under-claim', 'A failed requested engine or incomplete verification blocks reports, Trust Centers, exports, clean-posture claims and verified-fix badges. Disclosure is not a waiver.'],
  ['State the boundary', 'Every assessment lists what was tested and what was not. Implied completeness is an integrity failure.'],
  ['Respect a no', 'We do not chase. One clear offer, and a no is as useful as a yes.'],
];

export default function About() {
  return (
    <Layout>
      <PageHero
        label="About"
        accent="backdrop"
        title="Calm vigilance. Sudden readiness."
        lede="Epimetheus Red builds scoped assessment software for AI applications and autonomous agents. Current customer claims require complete real verification; historical demos do not establish production capability."
      />

      <section className="section" aria-labelledby="why-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">01</span> Why this exists
            </Reveal>
            <Reveal as="h2" i={1} id="why-title">
              A system prompt is configuration, not access control.
            </Reveal>
          </div>
          <div className="prose-sm">
            <Reveal as="p" i={1}>
              AI applications are wired to refunds, records, credentials and tools, and the boundary guarding them is
              often a paragraph of natural language. When untrusted input sits in the same context as the rules, prompt
              injection stops being a text bug and becomes an execution path.
            </Reveal>
            <Reveal as="p" i={2}>
              Point-in-time pentests describe an application that changes within days: prompts are edited, models are
              swapped upstream, tools and MCP servers are added. So we built a loop instead of a report, and made the
              retest the product.
            </Reveal>
            <Reveal as="p" i={3}>
              The name is deliberate. Epimetheus is the figure of hindsight; our job is to give you that hindsight before
              an incident, with evidence you can hand to a buyer or an auditor.
            </Reveal>
          </div>
        </div>
      </section>

      <section className="section founder" aria-labelledby="founder-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">02</span> Founder
            </Reveal>
            <Reveal as="h2" i={1} id="founder-title">
              Founder-led assessment work.
            </Reveal>
            <Reveal i={2} className="founder-card chamfer">
              <span className="founder-mark" aria-hidden="true">
                PB
              </span>
              <div>
                <p className="founder-name">{FOUNDER.name}</p>
                <p className="founder-title mono">{FOUNDER.title}</p>
                <p className="founder-place mono">{FOUNDER.place}</p>
              </div>
              <p className="founder-links">
                {FOUNDER.links.map(([label, url]) => (
                  <a key={url} className="textlink" href={url} rel="noopener">
                    {label} <Icon name="external" size={14} />
                  </a>
                ))}
              </p>
            </Reveal>
          </div>
          <div className="prose-sm">
            {FOUNDER.bio.map((p, i) => (
              <Reveal as="p" key={i} i={i + 1}>
                {p}
              </Reveal>
            ))}
            <Reveal i={3}>
              <p className="mini-h">Founder-supplied background, not independently audited</p>
              <ul className="ticks">
                {FOUNDER.record.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            </Reveal>
          </div>
        </div>
      </section>

      <section className="section" aria-labelledby="stage-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">03</span> Where we are
            </Reveal>
            <Reveal as="h2" i={1} id="stage-title">
              Early, founder-led, and honest about it.
            </Reveal>
            <Reveal as="p" i={2} className="lede">
              Epimetheus Red is founded and led by Parth Bhatt. Assessments are run and read out by the founder. There
              are no customer logos on this site because we will not show ones we have not earned.
            </Reveal>
          </div>
          <div className="stage-lists">
            <Reveal>
              <p className="mini-h">Present implementation — not a customer run attestation</p>
              <ul className="ticks">
                {SHIPPED.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </Reveal>
            <Reveal i={1}>
              <p className="mini-h">On the roadmap</p>
              <ul className="roadmap">
                {ROADMAP.map(([t, d]) => (
                  <li key={t}>
                    <span>{t}</span>
                    <span className="dim">{d}</span>
                  </li>
                ))}
              </ul>
            </Reveal>
          </div>
        </div>
      </section>

      <section className="section" aria-labelledby="principles-title">
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">04</span> How we work
          </Reveal>
          <Reveal as="h2" i={1} id="principles-title">
            Four rules we hold ourselves to.
          </Reveal>
          <ol className="principles">
            {PRINCIPLES.map(([t, b], i) => (
              <Reveal as="li" key={t} i={i}>
                <span className="mono label-n">0{i + 1}</span>
                <h3>{t}</h3>
                <p className="dim">{b}</p>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>

      <section className="section" aria-labelledby="contact-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">05</span> Contact
            </Reveal>
            <Reveal as="h2" i={1} id="contact-title">
              Talk to the person who runs the attack.
            </Reveal>
          </div>
          <Reveal i={1} className="contact-card chamfer">
            <a className="contact-mail mono" href="mailto:cto@parthbhatt.tech">
              <Icon name="arrow" size={18} /> cto@parthbhatt.tech
            </a>
            <p className="dim">Security research, assessments, and responsible disclosure of issues in our own platform.</p>
            <a className="textlink" href={href('research/')}>
              Read our research
            </a>
          </Reveal>
        </div>
      </section>

      <CtaBand />
    </Layout>
  );
}

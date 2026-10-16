import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import CtaBand from '../site/CtaBand.jsx';
import Reveal from '../sections/Reveal.jsx';
import Icon from '../site/Icon.jsx';
import { ConsoleFrame, FindingsFrame, LedgerFrame, TrustFrame, Sev } from '../site/Frames.jsx';
import { CAMPAIGN, CONTACT, CTA_LABEL, ENGINE_DETAIL, SCHEMA_SAMPLE } from '../content.js';
import { href } from '../site/links.js';

function EngineIndex() {
  return (
    <nav className="engine-index" aria-label="Engines">
      <ol className="wrap">
        {ENGINE_DETAIL.map((e, i) => (
          <li key={e.id}>
            <a href={`#${e.id}`}>
              <span className="mono">0{i + 1}</span>
              {e.name}
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}

function EngineBlock({ e, i }) {
  return (
    <section id={e.id} className="engine-block" aria-labelledby={`${e.id}-title`}>
      <div className="wrap engine-block-grid">
        <div className="engine-block-head">
          <Reveal as="p" className="label">
            <span className="label-n">0{i + 1}</span> {e.layer}
          </Reveal>
          <Reveal as="h2" i={1} id={`${e.id}-title`} className="engine-title">
            <Icon name={e.icon} size={30} className="icon engine-icon" />
            {e.name}
          </Reveal>
          <Reveal as="p" i={2} className="engine-q">
            {e.q}
          </Reveal>
          <Reveal as="p" i={3} className="engine-src mono">
            platform/app/{e.src}
          </Reveal>
        </div>
        <div className="engine-block-body">
          <Reveal i={1}>
            <h3 className="mini-h">What it finds</h3>
            <ul className="ticks">
              {e.finds.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          </Reveal>
          <Reveal i={2}>
            <h3 className="mini-h">How it runs</h3>
            <p className="dim">{e.how}</p>
            <pre className="cmd mono" tabIndex={0}>
              {e.run}
            </pre>
          </Reveal>
          <Reveal i={3} className="engine-sample">
            <span className="mono faint">finding</span>
            <Sev s={e.sample.sev} />
            <span className="mono">{e.sample.title}</span>
            <span className="mono faint">affected: {e.sample.affected}</span>
          </Reveal>
          {e.note && (
            <Reveal as="p" i={4} className="fine">
              {e.note}
            </Reveal>
          )}
        </div>
      </div>
    </section>
  );
}

export default function Platform() {
  return (
    <Layout>
      <PageHero
        label="Platform"
        accent="shards"
        title="Six engines. One campaign. One finding schema."
        lede="AI exploits cross layers: a prompt reaches a tool, the tool reaches data, the data was never meant to leave. Epimetheus Red attacks every layer in the same campaign and links the results on one graph."
      >
        <a className="btn" href={CONTACT}>
          {CTA_LABEL}
        </a>
        <a className="textlink" href={href('how-it-works/')}>
          How a campaign runs
        </a>
      </PageHero>
      <EngineIndex />
      {ENGINE_DETAIL.map((e, i) => (
        <EngineBlock key={e.id} e={e} i={i} />
      ))}

      <section className="section schema" aria-labelledby="schema-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">//</span> One schema
            </Reveal>
            <Reveal as="h2" i={1} id="schema-title">
              Six engines, one shape of finding.
            </Reveal>
            <Reveal as="p" i={2} className="lede">
              Every engine is normalised into the same finding and evidence model. That is what lets a prompt-injection
               finding from Entropy sit on the same graph as the tool boundary Atreides evaluates, the code sink
               Guardiant found and the web authorization path Hunter verifies.
            </Reveal>
          </div>
          <Reveal i={2}>
            <pre className="code-panel mono chamfer" tabIndex={0} aria-label="Unified finding schema sample">
              {SCHEMA_SAMPLE}
            </pre>
          </Reveal>
        </div>
      </section>

      <section id="product" className="section product-tour" aria-labelledby="tour-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">//</span> The product
              </Reveal>
              <Reveal as="h2" i={1} id="tour-title">
                Console, report, Trust Center.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              Shown on our reference run: campaign {CAMPAIGN.id} against SupportBot. {CAMPAIGN.coverageNote}
            </Reveal>
          </div>
          <div className="tour">
            <Reveal className="tour-wide">
              <ConsoleFrame />
            </Reveal>
            <Reveal>
              <FindingsFrame />
            </Reveal>
            <Reveal i={1}>
              <TrustFrame />
            </Reveal>
            <Reveal className="tour-wide">
              <LedgerFrame />
            </Reveal>
          </div>
          <Reveal className="cta-row">
            <a className="textlink" href={href('sample-report.html')}>
              Open the sample report
            </a>
          </Reveal>
        </div>
      </section>

       <CtaBand title="Run all six against your app." />
    </Layout>
  );
}

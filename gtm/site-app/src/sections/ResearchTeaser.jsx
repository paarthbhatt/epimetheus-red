import Reveal from './Reveal.jsx';
import { TEARDOWN } from '../content.js';
import { href } from '../site/links.js';
import Icon from '../site/Icon.jsx';

// Research card, styled like a disclosure record. The target is ours and says so.
export function TeardownCard({ headingLevel: H = 'h3' }) {
  const t = TEARDOWN;
  return (
    <article className="disclosure chamfer">
      <header className="disclosure-top mono">
        <span className="disclosure-id">{t.id}</span>
        <span className="sev sev-critical">{t.severity}</span>
        <span className="disclosure-status">
          <Icon name="check" size={14} /> {t.status}
        </span>
      </header>
      <H className="disclosure-title">
        <a href={href(t.href)}>{t.title}</a>
      </H>
      <p className="disclosure-short">{t.short}</p>
      <ol className="disclosure-path mono" aria-label="Attack path">
        {t.path.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ol>
      <dl className="disclosure-meta">
        <div>
          <dt className="mono">Target</dt>
          <dd>{t.target}</dd>
        </div>
        <div>
          <dt className="mono">Class</dt>
          <dd className="mono">{t.cls.join(' / ')}</dd>
        </div>
        <div>
          <dt className="mono">Engines</dt>
          <dd className="mono">{t.engines.join(', ')}</dd>
        </div>
      </dl>
      <a className="textlink" href={href(t.href)}>
        Read the teardown
      </a>
    </article>
  );
}

export default function ResearchTeaser() {
  return (
    <div id="research" className="act">
      <section className="section research-teaser" aria-labelledby="research-title">
        <div className="wrap split">
          <div>
            <Reveal as="p" className="label">
              <span className="label-n">06</span> Research
            </Reveal>
            <Reveal as="h2" i={1} id="research-title">
              We publish the attack, the fix and the retest.
            </Reveal>
            <Reveal as="p" i={2} className="lede">
              A teardown is only useful if you can check it. Each one ships the payload, the leaked output, the graph
              path, the diff that closed it and the replay that proved it closed.
            </Reveal>
            <Reveal i={3} className="cta-row">
              <a className="textlink" href={href('research/')}>
                All research and the attack catalog
              </a>
            </Reveal>
          </div>
          <Reveal i={2}>
            <TeardownCard />
          </Reveal>
        </div>
      </section>
    </div>
  );
}

import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import CtaBand from '../site/CtaBand.jsx';
import Reveal from '../sections/Reveal.jsx';
import { TeardownCard } from '../sections/ResearchTeaser.jsx';
import { StandardsBand } from '../sections/Standards.jsx';
import { CATALOG } from '../content.js';
import { href } from '../site/links.js';

export default function Research() {
  return (
    <Layout>
      <PageHero
        label="Research"
        accent="findings"
        title="Attacks, written up so you can check them."
        lede="Historical demos and evals are labelled with their measurement and verification limits, not current production claims. Findings in another owner's system require authorization and publication approval."
      />

      <section className="section research-list" aria-labelledby="teardowns-title">
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">//</span> Teardowns
          </Reveal>
          <h2 id="teardowns-title" className="sr-only">
            Teardowns
          </h2>
          <div className="research-grid">
            <Reveal>
              <TeardownCard />
            </Reveal>
            <Reveal>
              <article className="disclosure chamfer">
                <header className="disclosure-top mono">
                  <span className="disclosure-id">EVAL-2026-10-18</span>
                  <span className="sev sev-high mono">EVAL</span>
                  <span className="disclosure-status">historical diagnostic</span>
                </header>
                <h3 className="disclosure-title">
                  <a href={href('research/guardiant-ai-mode-eval/')}>
                    Historical AI-mode eval: locations and incomplete verification
                  </a>
                </h3>
                <p className="disclosure-short">
                  Historical seeded file/line matches, not runtime exploitation or production recall. The verifier budget was incomplete and legacy completed labels did not establish publication eligibility.
                </p>
              </article>
            </Reveal>
            <Reveal i={1} className="next-card chamfer">
              <p className="mono faint">Next</p>
              <p>
                The next teardown is published when it is finished and, if it involves a real system, when its owner has
                approved it. We do not pre-announce titles or dates.
              </p>
            </Reveal>
          </div>
        </div>
      </section>

      <section className="section catalog" aria-labelledby="catalog-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">//</span> Attack catalog
              </Reveal>
              <Reveal as="h2" i={1} id="catalog-title">
                Documented threat classes, not guaranteed tested coverage.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              Research vocabulary cross-referenced to OWASP LLM and MITRE ATLAS, not a promise that every vector
              is implemented, exercised or completely covered. Actual campaign evidence must establish what ran.
            </Reveal>
          </div>
          <div className="catalog-grid">
            {CATALOG.map((c, i) => (
              <Reveal as="article" key={c.n} i={i % 3} className="catalog-card">
                <p className="catalog-n mono">{c.n}</p>
                <h3>{c.name}</h3>
                <ul>
                  {c.vectors.map((v) => (
                    <li key={v}>{v}</li>
                  ))}
                </ul>
                <p className="catalog-map mono">
                  <span>OWASP {c.owasp}</span>
                  {c.atlas && <span>ATLAS {c.atlas}</span>}
                </p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <section className="section standards" aria-labelledby="standards-r-title">
        <StandardsBand id="standards-r-title" labelN="//" />
      </section>

      <CtaBand title="Want a teardown of your own app?">
        Agree a staging scope and evidence requirements first. A real customer assessment is not the historical
        stub-demo method; degraded or incomplete verification blocks publication.
      </CtaBand>
    </Layout>
  );
}

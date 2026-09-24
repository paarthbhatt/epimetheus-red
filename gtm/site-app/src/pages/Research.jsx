import Layout from '../site/Layout.jsx';
import PageHero from '../site/PageHero.jsx';
import CtaBand from '../site/CtaBand.jsx';
import Reveal from '../sections/Reveal.jsx';
import { TeardownCard } from '../sections/ResearchTeaser.jsx';
import { StandardsBand } from '../sections/Standards.jsx';
import { CATALOG } from '../content.js';

export default function Research() {
  return (
    <Layout>
      <PageHero
        label="Research"
        accent="findings"
        title="Attacks, written up so you can check them."
        lede="Every teardown carries the payload, the output, the graph path, the fix and the retest that proved it. Findings in someone else's system are published only with the owner's approval."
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
                Six threat classes. Eighteen named vectors.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              The catalog behind our campaigns, cross-mapped to the OWASP Top 10 for LLM Applications and MITRE ATLAS.
              It is documentation today; each engine ships the part of it that it can replay.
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
        The baseline assessment is the same method, pointed at your repository and staging endpoint, and the findings stay
        yours.
      </CtaBand>
    </Layout>
  );
}

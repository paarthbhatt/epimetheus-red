import Reveal from './Reveal.jsx';
import { CONTACT } from '../content.js';

export default function Cta({ still }) {
  return (
    <div id="cta" className="act">
      <section className="section cta" aria-labelledby="cta-title">
        {still && <img className="poster poster-cta" src="./brand/poster.webp" alt="" width="1200" height="1200" loading="lazy" />}
        <div className="wrap">
          <Reveal as="p" className="label">
            <span className="label-n">05</span> Start here
          </Reveal>
          <Reveal as="h2" i={1} id="cta-title">
            Get a security baseline.
          </Reveal>
          <Reveal as="p" i={2} className="lede">
            We connect to your AI application, run the five-engine campaign, and hand back verified findings with
            reproduction steps, fix guidance and a retest you can rerun after every change.
          </Reveal>
          <Reveal i={3} className="cta-row">
            <a className="btn" href={CONTACT}>
              Book a security baseline
            </a>
            <a className="textlink" href="./sample-report.html">
              Read a sample report
            </a>
          </Reveal>
          <Reveal as="p" i={4} className="fine honesty">
            Delivered today through the engagement CLI and a local dashboard. A hosted multi-tenant portal is on the
            roadmap.
          </Reveal>
        </div>
      </section>
    </div>
  );
}

import Reveal from './Reveal.jsx';
import { ConsoleFrame } from '../site/Frames.jsx';
import { href } from '../site/links.js';

export default function Product() {
  return (
    <div id="product" className="act">
      <section className="section product" aria-labelledby="product-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">07</span> The product
              </Reveal>
              <Reveal as="h2" i={1} id="product-title">
                Evidence before deliverables.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              A local operator console and publication-gated report/Trust Center paths. Degraded or incompletely
              verified runs cannot expose customer output. The historical demo below is diagnostic context, not an eligible report.
            </Reveal>
          </div>
          <Reveal i={1}>
            <ConsoleFrame />
          </Reveal>
          <Reveal i={2} className="cta-row product-links">
            <a className="textlink" href={href('platform/#product')}>
              Report and Trust Center
            </a>
            <a className="textlink" href={href('sample-report.html')}>
              Why the legacy sample is withheld
            </a>
          </Reveal>
        </div>
      </section>
    </div>
  );
}

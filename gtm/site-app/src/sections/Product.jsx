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
                What your team actually gets.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              An operator console, a client report with reproduction and fix guidance, and a public-safe Trust Center
              page. Below is the console on our reference run, not a mock with made-up numbers.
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
              Read a sample report
            </a>
          </Reveal>
        </div>
      </section>
    </div>
  );
}

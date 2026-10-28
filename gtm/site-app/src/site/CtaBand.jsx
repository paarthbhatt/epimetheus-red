import Reveal from '../sections/Reveal.jsx';
import { CONTACT, CTA_LABEL } from '../content.js';
import { href } from './links.js';

// The one action, repeated at the end of every page.
export default function CtaBand({ title = 'Find the attack path before someone else does.', children }) {
  return (
    <section className="cta-band" aria-labelledby="cta-band-title">
      <div className="wrap cta-band-inner chamfer">
        <div>
          <Reveal as="p" className="label">
            <span className="label-n">//</span> Assessment
          </Reveal>
          <Reveal as="h2" i={1} id="cta-band-title">
            {title}
          </Reveal>
          <Reveal as="p" i={2} className="lede">
            {children ??
              'An authorized repository and staging scope, with reviewed evidence and retest requirements. Delivery is conditional on complete real verification; degraded or incomplete runs cannot publish customer output.'}
          </Reveal>
        </div>
        <Reveal i={3} className="cta-row">
          <a className="btn" href={CONTACT}>
            {CTA_LABEL}
          </a>
          <a className="textlink" href={href('assessment/')}>
            What the assessment includes
          </a>
        </Reveal>
      </div>
    </section>
  );
}

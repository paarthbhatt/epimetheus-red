import { useRef } from 'react';
import * as m from 'motion/react-m';
import { usePinnedProgress } from '../scroll.js';
import { story } from '../story.js';
import { CONTACT, CTA_LABEL, ONE_LINER } from '../content.js';
import { href } from '../site/links.js';

const rise = (i) => ({
  initial: { opacity: 0, y: 24 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.9, delay: 0.1 + i * 0.12, ease: [0.2, 0.7, 0.1, 1] },
});

export default function Hero({ still, motionOn }) {
  const pin = useRef();
  usePinnedProgress(pin, {
    enabled: motionOn,
    length: '110%',
    onProgress: (p) => {
      story.ignite = p;
      pin.current?.style.setProperty('--ignite', p.toFixed(3));
    },
  });

  return (
    <div id="hero" className="act">
      <section ref={pin} className="pin hero" style={{ '--ignite': motionOn ? 0 : 1 }} aria-labelledby="hero-title">
        {still && (
          <img className="poster" src={href('brand/poster.webp')} alt="" width="1200" height="1200" decoding="async" />
        )}
        <div className="wrap hero-grid">
          <div className="hero-copy">
            <m.p className="eyebrow" {...rise(0)}>
              <span className="tick" aria-hidden="true" />
              Continuous security testing for AI apps and agents
            </m.p>
            {/* transform-only entrance: the headline is the LCP element, keep it painted */}
            <m.h1
              id="hero-title"
              initial={{ y: 28 }}
              animate={{ y: 0 }}
              transition={{ duration: 1, ease: [0.2, 0.7, 0.1, 1] }}
            >
              {ONE_LINER}
            </m.h1>
            <m.div className="cta-row hero-cta" {...rise(1)}>
              <a className="btn" href={CONTACT}>
                {CTA_LABEL}
              </a>
              <a className="textlink" href={href('how-it-works/')}>
                See how it works
              </a>
            </m.div>
            <m.div className="hero-status mono" {...rise(2)} aria-hidden="true">
              <span className="status-dot" />
              <span className="status-swap">
                <span className="status-a">standby / watching prompts, tools and permissions</span>
                <span className="status-b">signal / attack path reproduced, retest armed</span>
              </span>
            </m.div>
          </div>
        </div>
        {motionOn && (
          <div className="scroll-cue mono" aria-hidden="true">
            <span>scroll to ignite</span>
            <span className="cue-line" />
          </div>
        )}
      </section>
    </div>
  );
}

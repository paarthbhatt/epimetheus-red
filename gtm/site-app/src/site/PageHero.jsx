import * as m from 'motion/react-m';
import Accent from './Accent.jsx';

const rise = (i) => ({
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.8, delay: 0.05 + i * 0.1, ease: [0.2, 0.7, 0.1, 1] },
});

// Sub-page opener: section label, display headline, lede, optional actions/aside.
// `accent` names an ambient 3D scene drawn behind the right half of the hero.
export default function PageHero({ label, title, lede, children, aside, accent }) {
  return (
    <section className="page-hero" aria-labelledby="page-title">
      {accent && <Accent scene={accent} className="accent-hero" />}
      <div className="wrap page-hero-grid">
        <div>
          <m.p className="eyebrow" {...rise(0)}>
            <span className="tick" aria-hidden="true" />
            {label}
          </m.p>
          {/* transform-only entrance: the headline is the LCP element */}
          <m.h1 id="page-title" initial={{ y: 22 }} animate={{ y: 0 }} transition={{ duration: 0.9, ease: [0.2, 0.7, 0.1, 1] }}>
            {title}
          </m.h1>
          {lede && (
            <m.p className="lede page-lede" {...rise(1)}>
              {lede}
            </m.p>
          )}
          {children && (
            <m.div className="cta-row" {...rise(2)}>
              {children}
            </m.div>
          )}
        </div>
        {aside && (
          <m.div className="page-hero-aside" {...rise(2)}>
            {aside}
          </m.div>
        )}
      </div>
      <span className="hero-rule" aria-hidden="true" />
    </section>
  );
}

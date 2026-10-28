import { CONTACT, CTA_LABEL } from '../content.js';
import { NAV, href } from './links.js';

export default function Footer({ meta }) {
  return (
    <footer className="site-footer">
      <div className="wrap footer-grid">
        <div className="footer-brand">
          <a className="lockup small" href={href('')}>
            <img src={href('brand/emblem.png')} alt="" width="18" height="24" />
            <span>EPIMETHEUS RED</span>
          </a>
          <p className="faint">Scoped security testing. Evidence before confirmed findings and verified fixes.</p>
          <a className="btn btn-small" href={CONTACT}>
            {CTA_LABEL}
          </a>
        </div>
        <nav aria-label="Footer">
          <ul className="footer-links">
            <li>
              <a href={href('')}>Home</a>
            </li>
            {NAV.map((n) => (
              <li key={n.id}>
                <a href={href(n.to)}>{n.label}</a>
              </li>
            ))}
            <li>
              <a href={href('sample-report.html')}>Legacy sample withheld</a>
            </li>
          </ul>
        </nav>
        <div className="footer-fine">
          <p className="faint">
            A customer confirmed vulnerability requires real LLM adjudication and same-target reproduction.
            Code-review confirmed evidence is separately not runtime-proven.
          </p>
          <p className="faint">
            Historical research is labelled, not a production accuracy claim. Degraded or incompletely verified
            runs cannot publish reports, Trust Centers, exports, clean-posture claims or verified-fix badges.
          </p>
          <p className="faint mono">cto@parthbhatt.tech</p>
          {meta && <p className="faint mono">{meta}</p>}
        </div>
      </div>
    </footer>
  );
}

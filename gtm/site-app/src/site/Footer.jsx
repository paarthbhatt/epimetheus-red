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
          <p className="faint">Continuously attacks your AI application and verifies your fixes actually work.</p>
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
              <a href={href('sample-report.html')}>Sample report</a>
            </li>
          </ul>
        </nav>
        <div className="footer-fine">
          <p className="faint">
            Every number on this site comes from our own reference-target runs and repository. No customer logos, no
            invented metrics.
          </p>
          <p className="faint mono">parth@epimetheus.red</p>
          {meta && <p className="faint mono">{meta}</p>}
        </div>
      </div>
    </footer>
  );
}

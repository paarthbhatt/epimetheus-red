import { CONTACT } from '../content.js';

export default function Header() {
  return (
    <header className="site-header">
      <div className="wrap header-row">
        <a className="lockup" href="#hero" aria-label="Epimetheus Red, back to top">
          <img src="./brand/emblem.png" alt="" width="24" height="32" />
          <span>EPIMETHEUS RED</span>
        </a>
        <nav className="header-nav" aria-label="Sections">
          <a href="#problem">Problem</a>
          <a href="#engines">Engines</a>
          <a href="#loop">Loop</a>
          <a href="#graph">Graph</a>
        </nav>
        <a className="btn btn-small" href={CONTACT}>
          Book a baseline
        </a>
      </div>
    </header>
  );
}

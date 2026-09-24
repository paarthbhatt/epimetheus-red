import { useEffect, useRef, useState } from 'react';
import { CONTACT, CTA_LABEL } from '../content.js';
import { NAV, PAGE, href } from './links.js';
import Icon from './Icon.jsx';

export default function Header() {
  const [open, setOpen] = useState(false);
  const toggle = useRef();
  const panel = useRef();

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setOpen(false);
        toggle.current?.focus();
      }
    };
    const onClick = (e) => {
      if (!panel.current?.contains(e.target) && !toggle.current?.contains(e.target)) setOpen(false);
    };
    document.addEventListener('keydown', onKey);
    document.addEventListener('pointerdown', onClick);
    panel.current?.querySelector('a')?.focus();
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('pointerdown', onClick);
    };
  }, [open]);

  return (
    <header className={`site-header${open ? ' menu-open' : ''}`}>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <div className="wrap header-row">
        <a className="lockup" href={href('')} aria-label="Epimetheus Red home" aria-current={PAGE === 'home' ? 'page' : undefined}>
          <img src={href('brand/emblem.png')} alt="" width="24" height="32" />
          <span>EPIMETHEUS RED</span>
        </a>
        <nav className="header-nav" aria-label="Main">
          <ul ref={panel} id="site-menu" className="nav-list">
            {NAV.map((n) => {
              const here = n.id === PAGE || n.also?.includes(PAGE);
              return (
                <li key={n.id}>
                  <a href={href(n.to)} aria-current={here ? 'page' : undefined} onClick={() => setOpen(false)}>
                    {n.label}
                  </a>
                </li>
              );
            })}
            <li className="nav-cta-mobile">
              <a className="btn" href={CONTACT}>
                {CTA_LABEL}
              </a>
            </li>
          </ul>
        </nav>
        <a className="btn btn-small header-cta" href={CONTACT}>
          {CTA_LABEL}
        </a>
        <button
          ref={toggle}
          type="button"
          className="menu-toggle"
          aria-expanded={open}
          aria-controls="site-menu"
          onClick={() => setOpen((o) => !o)}
        >
          <Icon name={open ? 'close' : 'menu'} />
          <span className="sr-only">{open ? 'Close menu' : 'Open menu'}</span>
        </button>
      </div>
    </header>
  );
}

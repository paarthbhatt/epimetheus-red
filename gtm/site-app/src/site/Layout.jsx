import { useEffect } from 'react';
import { usePrefersReducedMotion } from '../useReducedMotion.js';
import { useSmoothScroll } from './useSmoothScroll.js';
import Header from './Header.jsx';
import Footer from './Footer.jsx';

// Shell for every sub-page. Home has its own shell (3D stage + pinned story).
export default function Layout({ children }) {
  const reduced = usePrefersReducedMotion();
  useSmoothScroll(!reduced);
  useEffect(() => {
    document.documentElement.dataset.motion = reduced ? 'reduced' : 'full';
  }, [reduced]);
  return (
    <>
      <Header />
      <main id="content" tabIndex={-1} className="subpage">
        {children}
      </main>
      <Footer />
    </>
  );
}

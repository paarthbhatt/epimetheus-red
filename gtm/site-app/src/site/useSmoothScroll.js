import { useEffect } from 'react';
import Lenis from 'lenis';

// Sub-pages: Lenis without the GSAP pin choreography. Skipped for reduced motion.
export function useSmoothScroll(enabled) {
  useEffect(() => {
    if (!enabled) return;
    const lenis = new Lenis({ lerp: 0.12, wheelMultiplier: 0.9, autoRaf: true, anchors: { offset: -88 } });
    return () => lenis.destroy();
  }, [enabled]);
}

import { useLayoutEffect } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { story, STATIONS } from './story.js';

gsap.registerPlugin(ScrollTrigger);

// Pins a section's stage for `length` of extra scroll and reports 0..1 progress.
// Called from each section's layout effect, so pins are created in page order.
export function usePinnedProgress(ref, { enabled, length, onProgress }) {
  useLayoutEffect(() => {
    if (!enabled || !ref.current) return;
    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: ref.current,
        start: 'top top',
        end: `+=${length}`,
        pin: true,
        scrub: true,
        anticipatePin: 1,
        onUpdate: (self) => onProgress(self.progress),
      });
    });
    return () => ctx.revert();
    // onProgress is stable by contract (setters / story writes)
  }, [enabled, length]); // eslint-disable-line react-hooks/exhaustive-deps
}

// Lenis smooth scroll driven by the GSAP ticker, plus the station tracker that
// tells the 3D scene which act of the story is on screen. Runs after the
// sections' pins exist (parent layout effects fire after children).
export function useStoryScroll(enabled) {
  useLayoutEffect(() => {
    if (!enabled) {
      story.station = 0;
      story.ignite = 1;
      return;
    }
    const lenis = new Lenis({ lerp: 0.11, wheelMultiplier: 0.9 });
    lenis.on('scroll', ScrollTrigger.update);
    const tick = (t) => lenis.raf(t * 1000);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);

    const onAnchor = (e) => {
      const a = e.target.closest('a[href^="#"]');
      if (!a) return;
      const el = document.querySelector(a.getAttribute('href'));
      if (!el) return;
      e.preventDefault();
      lenis.scrollTo(el, { offset: 0 });
    };
    document.addEventListener('click', onAnchor);

    const ctx = gsap.context(() => {
      STATIONS.forEach(([id, station]) => {
        ScrollTrigger.create({
          trigger: `#${id}`,
          start: 'top 55%',
          end: 'bottom 55%',
          onToggle: (self) => {
            if (self.isActive) {
              story.station = station;
              document.documentElement.dataset.station = id;
            }
          },
        });
      });
    });
    const refresh = () => ScrollTrigger.refresh();
    document.fonts?.ready.then(refresh);
    window.addEventListener('load', refresh);
    return () => {
      ctx.revert();
      gsap.ticker.remove(tick);
      document.removeEventListener('click', onAnchor);
      window.removeEventListener('load', refresh);
      lenis.destroy();
    };
  }, [enabled]);
}

import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { usePrefersReducedMotion } from '../useReducedMotion.js';
import { StageBoundary, hasWebGL2, usePageVisible, whenIdle } from '../stageSupport.jsx';

// three, R3F and the accent scenes live in their own chunk, fetched only after the
// page is idle and the accent is near the viewport.
const AccentStage = lazy(() => import('../three/AccentStage.jsx'));

const HEADER = 76; // fixed site header height
const clamp01 = (x) => Math.min(1, Math.max(0, x));

// An ambient 3D layer behind or beside sub-page content. It renders nothing at all
// for reduced motion or without WebGL2/WebGPU, so those visitors get the approved
// static page unchanged. While mounted, the frame loop only runs when the accent is
// on screen and the tab is visible.
export default function Accent({ scene, className = '' }) {
  const reduced = usePrefersReducedMotion();
  const [failed, setFailed] = useState(() => !hasWebGL2());
  const [backend, setBackend] = useState(null);
  const [idle, setIdle] = useState(false);
  const [near, setNear] = useState(false);
  const [onScreen, setOnScreen] = useState(false);
  const visible = usePageVisible();
  const box = useRef();
  // enter: 0 -> 1 as the accent scrolls into view; exit: 0 -> 1 as it scrolls away under the header
  const drive = useRef({ enter: 0, exit: 0 });
  const off = reduced || failed;

  useEffect(() => {
    if (off) return;
    return whenIdle(() => setIdle(true), 1500);
  }, [off]);

  useEffect(() => {
    if (off) return;
    const el = box.current;
    const nearIO = new IntersectionObserver(([e]) => e.isIntersecting && setNear(true), { rootMargin: '50% 0px' });
    const seeIO = new IntersectionObserver(([e]) => setOnScreen(e.isIntersecting));
    nearIO.observe(el);
    seeIO.observe(el);
    const measure = () => {
      const r = el.getBoundingClientRect();
      drive.current.enter = clamp01((innerHeight - r.top) / (innerHeight * 0.7));
      drive.current.exit = clamp01((HEADER - r.top) / Math.max(1, r.height));
    };
    measure();
    window.addEventListener('scroll', measure, { passive: true });
    window.addEventListener('resize', measure);
    return () => {
      nearIO.disconnect();
      seeIO.disconnect();
      window.removeEventListener('scroll', measure);
      window.removeEventListener('resize', measure);
    };
  }, [off]);

  useEffect(() => {
    document.documentElement.dataset.stage = off ? 'static' : backend ?? 'loading';
  }, [off, backend]);

  if (off) return null;
  return (
    <div ref={box} className={`accent ${className}`} data-accent={scene} aria-hidden="true">
      {idle && near && (
        <StageBoundary onFail={() => setFailed(true)}>
          <Suspense fallback={null}>
            <AccentStage scene={scene} active={onScreen && visible} drive={drive} onBackend={setBackend} />
          </Suspense>
        </StageBoundary>
      )}
    </div>
  );
}

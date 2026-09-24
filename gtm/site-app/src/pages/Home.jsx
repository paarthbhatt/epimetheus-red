import { Suspense, lazy, useEffect, useState } from 'react';
import { usePrefersReducedMotion } from '../useReducedMotion.js';
import { useStoryScroll } from '../scroll.js';
import { StageBoundary, hasWebGL2, usePageVisible, whenIdle } from '../stageSupport.jsx';
import Header from '../site/Header.jsx';
import Footer from '../site/Footer.jsx';
import Hero from '../sections/Hero.jsx';
import Proof from '../sections/Proof.jsx';
import Lifecycle from '../sections/Lifecycle.jsx';
import Problem from '../sections/Problem.jsx';
import Engines from '../sections/Engines.jsx';
import Loop from '../sections/Loop.jsx';
import Graph from '../sections/Graph.jsx';
import ResearchTeaser from '../sections/ResearchTeaser.jsx';
import Product from '../sections/Product.jsx';
import Standards from '../sections/Standards.jsx';
import Cta from '../sections/Cta.jsx';

// The 3D bundle (three, R3F, drei) is split out and only fetched once the page is idle.
const Stage = lazy(() => import('../three/Stage.jsx'));

export default function Home() {
  const reduced = usePrefersReducedMotion();
  const [load3D, setLoad3D] = useState(false);
  const [failed, setFailed] = useState(() => !hasWebGL2());
  const [backend, setBackend] = useState(null);
  const still = reduced || failed;

  useStoryScroll(!reduced);

  const visible = usePageVisible();

  useEffect(() => {
    if (still) return;
    return whenIdle(() => setLoad3D(true));
  }, [still]);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.motion = reduced ? 'reduced' : 'full';
    root.dataset.stage = still ? 'poster' : backend ?? 'loading';
    if (new URLSearchParams(location.search).has('poster')) root.dataset.capture = '';
  }, [reduced, still, backend]);

  return (
    <>
      <div className="stage" aria-hidden="true">
        {!still && load3D && (
          <StageBoundary onFail={() => setFailed(true)}>
            <Suspense fallback={null}>
              <Stage onBackend={setBackend} paused={!visible} />
            </Suspense>
          </StageBoundary>
        )}
      </div>
      <Header />
      <main id="content" tabIndex={-1}>
        <Hero still={still} motionOn={!reduced} />
        <Proof />
        <Lifecycle />
        <Problem />
        <Engines motionOn={!reduced} />
        <Loop motionOn={!reduced} />
        <Graph motionOn={!reduced} still={still} />
        <ResearchTeaser />
        <Product />
        <Standards />
        <Cta still={still} />
      </main>
      <Footer meta={backend ? `render: ${backend}` : null} />
    </>
  );
}

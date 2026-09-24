import { useRef, useState } from 'react';
import { usePinnedProgress } from '../scroll.js';
import { story } from '../story.js';
import { ENGINES } from '../content.js';
import { href } from '../site/links.js';

export default function Engines({ motionOn }) {
  const pin = useRef();
  const [active, setActive] = useState(motionOn ? 0 : -1);
  usePinnedProgress(pin, {
    enabled: motionOn,
    length: '400%',
    onProgress: (p) => {
      const i = Math.min(ENGINES.length - 1, Math.floor(p * ENGINES.length));
      story.engine = i;
      setActive((cur) => (cur === i ? cur : i));
    },
  });

  return (
    <div id="engines" className="act">
      <section ref={pin} className={`pin section engines${motionOn ? '' : ' static'}`} aria-labelledby="engines-title">
        <div className="wrap engines-grid">
          <div>
            <p className="label">
              <span className="label-n">03</span> Five engines, one campaign
            </p>
            <h2 id="engines-title">Five layers attacked at once. One finding schema.</h2>
            <ol className="engine-list">
              {ENGINES.map((e, i) => (
                <li key={e.name} className={`engine${active === i ? ' is-active' : ''}`} aria-current={active === i ? 'true' : undefined}>
                  <div className="engine-top">
                    <span className="engine-n mono">0{i + 1}</span>
                    <span className="engine-name">{e.name}</span>
                    <span className="engine-layer mono">{e.layer}</span>
                  </div>
                  <p className="engine-body">{e.body}</p>
                </li>
              ))}
            </ol>
            <a className="textlink engines-more" href={href('platform/')}>
              What each engine finds
            </a>
          </div>
          {motionOn && (
            <div className="engine-counter mono" aria-hidden="true">
              <span className="counter-now">0{Math.max(0, active) + 1}</span>
              <span className="counter-of">/ 05</span>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

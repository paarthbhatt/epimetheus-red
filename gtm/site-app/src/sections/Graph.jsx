import { useRef, useState } from 'react';
import { usePinnedProgress } from '../scroll.js';
import { story } from '../story.js';
import { ATTACK_PATH, GRAPH_CHAIN } from '../content.js';
import { href } from '../site/links.js';

export default function Graph({ motionOn, still }) {
  const pin = useRef();
  const [hop, setHop] = useState(motionOn ? -1 : ATTACK_PATH.length - 1);
  usePinnedProgress(pin, {
    enabled: motionOn,
    length: '220%',
    onProgress: (p) => {
      const t = Math.min(1, p / 0.8);
      story.trace = t;
      const i = Math.min(ATTACK_PATH.length - 1, Math.floor(t * ATTACK_PATH.length - 0.001));
      setHop((cur) => (cur === i ? cur : i));
    },
  });

  return (
    <div id="graph" className="act">
      <section ref={pin} className="pin section graph" aria-labelledby="graph-title">
        <div className="wrap graph-grid">
          <div className="graph-copy">
            <p className="label">
              <span className="label-n">05</span> The moat
            </p>
            <h2 id="graph-title">A graph is context. Execution evidence is proof.</h2>
            <p className="lede">
              The unified model can retain discovered, declared and observed relationships. This historical
              SupportBot diagram is illustrative: graph connectivity does not establish that a real model
              executed an exploit or called the refund tool.
            </p>
            <ol className="path-list mono" aria-label="Attack path on the SupportBot reference target">
              <li className={hop >= 0 ? 'on' : ''}>
                <span className="path-node">{ATTACK_PATH[0][0]}</span>
              </li>
              {ATTACK_PATH.map(([, dst, rel], i) => (
                <li key={dst} className={hop >= i ? 'on' : ''}>
                  <span className="path-rel">{rel}</span>
                  <span className="path-node">{dst}</span>
                </li>
              ))}
            </ol>
            <p className="chain mono" aria-label="Graph node types">
              {GRAPH_CHAIN.map((c, i) => (
                <span key={c}>
                  {c}
                  {i < GRAPH_CHAIN.length - 1 && <span className="chain-sep"> / </span>}
                </span>
              ))}
            </p>
            <a className="textlink graph-more" href={href('how-it-works/#graph')}>
              Walk the attack path
            </a>
          </div>
          {still && <p className="graph-note fine">Historical stub-demo manifest, not an executed exploit-chain attestation.</p>}
        </div>
        {!still && <p className="graph-source mono">Historical SupportBot stub demo / illustrative manifest</p>}
      </section>
    </div>
  );
}

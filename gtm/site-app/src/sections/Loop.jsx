import { useRef, useState } from 'react';
import { usePinnedProgress } from '../scroll.js';
import { LOOP, RECEIPT, REFERENCE_RUN } from '../content.js';

// Display required evidence, never an unqualified legacy or synthetic fixed receipt.
function Receipt({ armed }) {
  return (
    <pre className="receipt-code mono" aria-label="Required fix evidence, not a run result">
      {RECEIPT.split('\n').map((line, i) => {
        const hot = /eligible baseline|same authorized target|changed source|replay completed/.test(line);
        return (
          <span key={i} className={`rl${hot && armed ? ' hot' : ''}`}>
            {line}
            {'\n'}
          </span>
        );
      })}
    </pre>
  );
}

export default function Loop({ motionOn }) {
  const pin = useRef();
  const [step, setStep] = useState(motionOn ? 0 : LOOP.length - 1);
  usePinnedProgress(pin, {
    enabled: motionOn,
    length: '300%',
    onProgress: (p) => {
      pin.current?.style.setProperty('--loop', p.toFixed(3));
      const i = Math.min(LOOP.length - 1, Math.floor(p * LOOP.length));
      setStep((cur) => (cur === i ? cur : i));
    },
  });
  const armed = step >= 4;

  return (
    <div id="loop" className="act">
      <section ref={pin} className="pin section loop" style={{ '--loop': motionOn ? 0 : 1 }} aria-labelledby="loop-title">
        <div className="wrap">
          <div className="loop-head">
            <p className="label">
              <span className="label-n">04</span> The fix loop
            </p>
            <h2 id="loop-title">A fix needs changed same-target replay evidence. Not a vanished scanner hit.</h2>
          </div>
          <ol className="loop-track">
            {LOOP.map((s, i) => (
              <li key={s.step} className={`loop-step${i <= step ? ' is-done' : ''}${i === step ? ' is-active' : ''}`}>
                <span className="loop-n mono">0{i + 1}</span>
                <span className="loop-name">{s.step}</span>
                <p className="loop-body">{s.body}</p>
              </li>
            ))}
            <span className="loop-rail" aria-hidden="true">
              <span className="loop-fill" />
            </span>
          </ol>
          <div className="loop-proof">
            <div className={`receipt${armed ? ' armed' : ''}`}>
              <div className="receipt-bar mono">
                <span>required evidence · not a run result</span>
                <span className={`receipt-state${armed ? ' on' : ''}`}>{armed ? 'gate required' : 'candidate'}</span>
              </div>
              <Receipt armed={armed} />
            </div>
            <div className="refrun">
              <p className="refrun-title mono">Historical SupportBot sample: current proof not established</p>
              <dl className="refrun-grid">
                {REFERENCE_RUN.map((r) => (
                  <div key={r.k} className="refrun-cell">
                    <dt className="mono">{r.k}</dt>
                    <dd>
                      <span className="refrun-v">{r.v}</span>
                      <span className="refrun-note mono">{r.note}</span>
                    </dd>
                  </div>
                ))}
              </dl>
              <p className="fine">
                Historical direct-HTTP notes on a deterministic stub do not prove a real model executed the refund.
                Legacy scanner-disappearance receipts cannot establish an eligible current verified fix.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

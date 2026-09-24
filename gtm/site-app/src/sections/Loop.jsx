import { useRef, useState } from 'react';
import { usePinnedProgress } from '../scroll.js';
import { LOOP, RECEIPT, REFERENCE_RUN } from '../content.js';

// Highlights the lines of the real receipt that the Retest and Prove steps produce.
function Receipt({ armed }) {
  return (
    <pre className="receipt-code mono" aria-label="Verified retest receipt">
      {RECEIPT.split('\n').map((line, i) => {
        const hot = /"outcome"|"status": "fixed"|"verified"|hardening_delta/.test(line);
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
            <h2 id="loop-title">A finding closes when the exploit stops working. Not when a ticket does.</h2>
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
                <span>retest receipt</span>
                <span className={`receipt-state${armed ? ' on' : ''}`}>{armed ? 'fixed / verified' : 'reproduced'}</span>
              </div>
              <Receipt armed={armed} />
            </div>
            <div className="refrun">
              <p className="refrun-title mono">Reference run: demo-target vs demo-target-hardened</p>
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
                The live injection-to-refund path was replayed against the hardened build: ingress rejected it, the
                refund tool refused the unauthenticated call.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

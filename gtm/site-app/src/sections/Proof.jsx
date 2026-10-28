import Reveal from './Reveal.jsx';
import { PROOF } from '../content.js';

// Proof band: only numbers we can point at, each with its source.
export default function Proof() {
  return (
    <div id="proof" className="act">
      <section className="proof" aria-labelledby="proof-title">
        <div className="wrap">
          <h2 id="proof-title" className="sr-only">
            Capability boundaries and required evidence
          </h2>
          <ul className="proof-grid">
            {PROOF.map((p, i) => (
              <Reveal as="li" key={p.unit} i={i % 3} className="proof-cell">
                <p className="proof-v">
                  <span>{p.v}</span>
                  <span className="proof-unit mono">{p.unit}</span>
                </p>
                <p className="proof-label">{p.label}</p>
                <p className="proof-src mono">{p.src}</p>
              </Reveal>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}

import Reveal from './Reveal.jsx';
import { STANDARDS } from '../content.js';

export function StandardsBand({ id = 'standards-title', labelN = '08' }) {
  return (
    <div className="wrap standards-grid">
      <div>
        <Reveal as="p" className="label">
          <span className="label-n">{labelN}</span> Standards
        </Reveal>
        <Reveal as="h2" i={1} id={id}>
          Mapped to the frameworks your reviewers use.
        </Reveal>
        <Reveal as="p" i={2} className="fine standards-note">
          {STANDARDS.notClaimed}
        </Reveal>
      </div>
      <div className="standards-cols">
        <Reveal i={1} className="std">
          <p className="std-name">OWASP Top 10 for LLM Applications</p>
          <p className="std-sub mono">2025 list · attack catalog cross-map</p>
          <ul>
            {STANDARDS.owasp.map(([k, v]) => (
              <li key={k}>
                <span className="std-id mono">{k}</span>
                {v}
              </li>
            ))}
          </ul>
        </Reveal>
        <Reveal i={2} className="std">
          <p className="std-name">MITRE ATLAS</p>
          <p className="std-sub mono">technique ids · attack catalog cross-map</p>
          <ul>
            {STANDARDS.atlas.map(([k, v]) => (
              <li key={k}>
                <span className="std-id mono">{k}</span>
                {v}
              </li>
            ))}
          </ul>
        </Reveal>
      </div>
    </div>
  );
}

export default function Standards() {
  return (
    <div id="standards" className="act">
      <section className="section standards" aria-labelledby="standards-title">
        <StandardsBand />
      </section>
    </div>
  );
}

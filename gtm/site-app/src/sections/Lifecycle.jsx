import Reveal from './Reveal.jsx';
import { LIFECYCLE } from '../content.js';
import { href } from '../site/links.js';
import Icon from '../site/Icon.jsx';

export default function Lifecycle() {
  return (
    <div id="lifecycle" className="act">
      <section className="section lifecycle" aria-labelledby="lifecycle-title">
        <div className="wrap">
          <div className="split-head">
            <div>
              <Reveal as="p" className="label">
                <span className="label-n">01</span> The lifecycle
              </Reveal>
              <Reveal as="h2" i={1} id="lifecycle-title">
                Discover. Attack. Verify. Prove. Watch.
              </Reveal>
            </div>
            <Reveal as="p" i={2} className="lede">
              A scoped workflow: discover relevant surfaces, run applicable checks, require real LLM adjudication
              and same-target reproduction, then publish eligible evidence or communicate a blocker. Scheduling is operator-managed.
            </Reveal>
          </div>
          <ol className="cycle">
            {LIFECYCLE.map((s, i) => (
              <Reveal as="li" key={s.verb} i={i} className="cycle-step">
                <a href={href(`how-it-works/#${s.verb.toLowerCase()}`)} className="cycle-link">
                  <span className="cycle-n mono">0{i + 1}</span>
                  <span className="cycle-verb">{s.verb}</span>
                  <span className="cycle-line">{s.line}</span>
                  <span className="cycle-mod mono">{s.module}</span>
                  <Icon name="arrow" className="icon cycle-arrow" size={18} />
                </a>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>
    </div>
  );
}

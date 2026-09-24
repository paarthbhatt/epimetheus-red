import Reveal from './Reveal.jsx';
import { PROBLEMS } from '../content.js';

export default function Problem() {
  return (
    <div id="problem" className="act">
      <section className="section problem" aria-labelledby="problem-title">
        <div className="wrap">
          <div className="problem-head">
            <Reveal as="p" className="label">
              <span className="label-n">02</span> The problem
            </Reveal>
            <Reveal as="h2" i={1} id="problem-title">
              AI apps ship with the attack path already wired in.
            </Reveal>
            <Reveal as="p" i={2} className="lede">
              System prompts change in minutes, models change upstream, tool bindings and MCP servers keep
              expanding. A point-in-time pentest describes an application that no longer exists.
            </Reveal>
          </div>
          <ol className="problem-list">
            {PROBLEMS.map((p, i) => (
              <Reveal as="li" key={p.id} i={i} className="problem-row">
                <span className="problem-id mono">{p.id}</span>
                <h3>{p.title}</h3>
                <p>{p.body}</p>
                <code className="trace mono">{p.trace}</code>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>
    </div>
  );
}

import { useEffect, useRef } from 'react';
import Accent from './Accent.jsx';
import { ATTACK_STEPS } from '../content.js';
import { story } from '../story.js';

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const LINE = 0.6; // a step is "reached" when its top crosses 60% of the viewport
const RAMP = 0.22; // ...and fully lit a further 22% of the viewport later

// How it works: the five nodes of the attack path as reading steps, with the 3D
// chain held in a sticky column beside them. Scrolling a step into view lights its
// node (story.walk, 0..1) and the red trace advances to it, so the graph is on
// screen the whole time the steps are read. Without 3D the column collapses and
// the steps read on their own (see .walk in site.css).
export default function AttackWalk() {
  const list = useRef();

  useEffect(() => {
    const steps = [...list.current.children];
    const measure = () => {
      const vh = innerHeight;
      let reached = 0;
      let current = 0;
      steps.forEach((el, i) => {
        const top = el.getBoundingClientRect().top;
        const f = clamp01((vh * LINE - top) / (vh * RAMP));
        if (i > 0) reached += f;
        if (top < vh * LINE) current = i;
        el.classList.toggle('on', i === 0 || f > 0.5);
      });
      steps.forEach((el, i) => el.classList.toggle('current', i === current));
      story.walk = reached / (steps.length - 1);
    };
    measure();
    addEventListener('scroll', measure, { passive: true });
    addEventListener('resize', measure);
    return () => {
      removeEventListener('scroll', measure);
      removeEventListener('resize', measure);
      story.walk = -1;
    };
  }, []);

  return (
    <div className="walk">
      <ol ref={list} className="walk-steps">
        {ATTACK_STEPS.map((s, i) => (
          <li key={s.node} className="walk-step">
            <p className="walk-node mono">
              <span className="label-n">0{i + 1}</span> {s.node}
            </p>
            <h3>{s.title}</h3>
            <p className="dim">{s.body}</p>
            <code className="trace mono">{s.trace}</code>
            {s.rel && <p className="walk-rel mono">{s.rel}</p>}
          </li>
        ))}
      </ol>
      <div className="walk-figure">
        <Accent scene="path" className="accent-walk" />
      </div>
    </div>
  );
}

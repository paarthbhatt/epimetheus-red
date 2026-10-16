import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { engineGeometries } from '../EngineRing.jsx';
import { createFacetMaterial } from '../facetMaterial.js';
import { story } from '../../story.js';
import { damp } from '../damp.js';
import Dust from './Dust.jsx';

const COUNT = 6;
const R = 1.7;
const DWELL = 4.5; // seconds each engine holds the red signal

// Platform: the six engine solids from the Home carousel (Guardiant, Entropy,
// Leviathan, Agentyc, Atreides, Hunter in order), ambient and slowly orbiting. The red signal
// passes from one engine to the next, never more than one at a time.
export default function Shards({ drive }) {
  const orbit = useRef();
  const nodes = useRef([]);
  const { geos, mats } = useMemo(() => {
    const geos = engineGeometries();
    const mats = geos.map(() =>
      createFacetMaterial({ origin: [0, 0.6, 0.3], span: 1.1, base: '#7a8088', rim: 0.6, seamSilver: 0.3, roughness: 0.35 }),
    );
    return { geos, mats };
  }, []);
  const st = useRef({ ig: new Array(COUNT).fill(0), lift: 0 });

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const v = st.current;
    v.lift = damp(v.lift, drive.current.exit, 3, dt);
    const o = orbit.current;
    o.position.set(0.75, 0.1 + v.lift * 1.2, -0.6);
    o.rotation.set(0.42 + Math.sin(t * 0.15) * 0.05 + story.pointerY * 0.05, t * 0.09 + story.pointerX * 0.1, 0.12);
    const focus = Math.floor(t / DWELL) % COUNT;
    for (let i = 0; i < COUNT; i++) {
      v.ig[i] = damp(v.ig[i], i === focus ? 1 : 0, 1.1, dt);
      mats[i].uniforms.ignite.value = v.ig[i];
      const n = nodes.current[i];
      n.rotation.set(Math.sin(t * 0.3 + i) * 0.3, t * 0.26 + i * 1.3, 0);
      n.position.y = Math.sin(t * 0.45 + i * 1.7) * 0.14;
    }
  });

  return (
    <>
      <group ref={orbit} scale={0.82}>
        {geos.map((geo, i) => {
          const a = (i / COUNT) * Math.PI * 2;
          return (
            <group key={i} position={[Math.sin(a) * R, 0, Math.cos(a) * R]}>
              <mesh ref={(el) => (nodes.current[i] = el)} geometry={geo} material={mats[i].material} />
            </group>
          );
        })}
      </group>
      <Dust count={30} spread={[5.5, 3.6, 3]} center={[0.4, 0, -0.8]} opacity={0.6} seed={17} />
    </>
  );
}

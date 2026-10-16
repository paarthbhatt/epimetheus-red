import { useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import {
  BoxGeometry, OctahedronGeometry, IcosahedronGeometry, DodecahedronGeometry, TetrahedronGeometry,
  CylinderGeometry, BufferGeometry, Float32BufferAttribute, LineBasicNodeMaterial, Color,
} from 'three/webgpu';
import { facetize } from './facets.js';
import { createFacetMaterial } from './facetMaterial.js';
import { story } from '../story.js';
import { damp } from './damp.js';

const R = 1.55;
const COUNT = 6;
const DIM = new Color('#2c3036');
const RED = new Color('#E8232A');

// One distinct faceted solid per engine, arranged as a carousel around the
// campaign core. The focused engine rotates to the front and ignites red.
export function engineGeometries() {
  return [
    new OctahedronGeometry(0.42, 0),
    new IcosahedronGeometry(0.4, 0),
    new TetrahedronGeometry(0.5, 0),
    new DodecahedronGeometry(0.4, 0),
    new CylinderGeometry(0.3, 0.42, 0.55, 6, 1),
    new BoxGeometry(0.48, 0.48, 0.48),
  ].map((g, i) => facetize(g, 101 + i));
}

export default function EngineRing() {
  const group = useRef();
  const ring = useRef();
  const nodes = useRef([]);
  const { geos, mats, core, spokes } = useMemo(() => {
    const geos = engineGeometries();
    const mats = geos.map(() => createFacetMaterial({ origin: [0, 0.6, 0.3], span: 1.1, rim: 0.5, seamSilver: 0.2 }));
    const core = {
      geo: facetize(new OctahedronGeometry(0.22, 0), 3),
      mat: createFacetMaterial({ origin: [0, 0.3, 0], span: 0.5, seamSilver: 0.25 }),
    };
    const spokes = Array.from({ length: COUNT }, (_, i) => {
      const a = (i / COUNT) * Math.PI * 2;
      const g = new BufferGeometry();
      g.setAttribute('position', new Float32BufferAttribute([0, 0, 0, Math.sin(a) * R, 0, Math.cos(a) * R], 3));
      const m = new LineBasicNodeMaterial({ color: DIM.clone(), transparent: true, opacity: 0.9 });
      return { g, m };
    });
    return { geos, mats, core, spokes };
  }, []);
  const aspect = useThree((s) => s.viewport.aspect);
  const st = useRef({ w: 0, rot: 0, focus: new Array(COUNT).fill(0) });

  useFrame((state, dt) => {
    const v = st.current;
    const active = story.station === 2;
    v.w = damp(v.w, active ? 1 : 0, active ? 3 : 6, dt);
    const g = group.current;
    g.visible = v.w > 0.01;
    if (!g.visible) return;
    const narrow = aspect < 0.9;
    g.position.set(narrow ? 0 : 1.9, narrow ? 1.25 : -0.1, narrow ? -1.6 : 0);
    g.scale.setScalar(Math.max(v.w, 0.0001) * (narrow ? 0.85 : 1));
    const f = Math.max(0, story.engine);
    // shortest rotation that brings engine f to the front (+z)
    const target = -(f / COUNT) * Math.PI * 2;
    v.rot = damp(v.rot, target, 3.2, dt);
    ring.current.rotation.set(0.32 + story.pointerY * 0.05, v.rot + story.pointerX * 0.12, 0);
    const t = state.clock.elapsedTime;
    for (let i = 0; i < COUNT; i++) {
      const on = story.engine === i ? 1 : 0;
      v.focus[i] = damp(v.focus[i], on, 4, dt);
      mats[i].uniforms.ignite.value = v.focus[i];
      const n = nodes.current[i];
      n.rotation.y = t * 0.35 + i;
      n.rotation.x = Math.sin(t * 0.5 + i) * 0.2;
      n.scale.setScalar(1 + v.focus[i] * 0.22);
      spokes[i].m.color.copy(DIM).lerp(RED, v.focus[i]);
    }
    core.mat.uniforms.ignite.value = story.engine >= 0 ? 0.6 : 0;
  });

  return (
    <group ref={group}>
      <group ref={ring}>
        <mesh geometry={core.geo} material={core.mat.material} />
        {spokes.map(({ g, m }, i) => (
          <lineSegments key={`s${i}`} geometry={g} material={m} />
        ))}
        {geos.map((geo, i) => {
          const a = (i / COUNT) * Math.PI * 2;
          return (
            <mesh
              key={i}
              ref={(el) => (nodes.current[i] = el)}
              geometry={geo}
              material={mats[i].material}
              position={[Math.sin(a) * R, 0, Math.cos(a) * R]}
            />
          );
        })}
      </group>
    </group>
  );
}

import { useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { createHelmetGeometry } from './helmetGeometry.js';
import { createFacetMaterial } from './facetMaterial.js';
import { story } from '../story.js';
import { damp } from './damp.js';
import Embers from './Embers.jsx';

const EMBERS = typeof window !== 'undefined' && window.matchMedia('(max-width: 760px)').matches ? 40 : 90;

// Per-station pose: [x, y, z, rotY, scale]. Wide = desktop, narrow = portrait.
const WIDE = {
  0: [1.75, -0.05, 0, -0.55, 1],
  // Problem: three-quarter, never side-on. In pure profile the shell's silhouette
  // loses the slit, brow and cheek guards and reads as a smooth ovoid.
  1: [2.55, 0.32, -0.6, -0.78, 0.82],
  5: [2.0, 0.0, 0, -0.35, 0.95],
  6: [0, -0.1, 0, -0.5, 0.95], // poster capture
};
const NARROW = {
  0: [0, 0.95, -1.2, -0.45, 0.78],
  1: [0.4, 1.1, -2.2, -0.78, 0.7],
  5: [0, 1.0, -1.2, -0.3, 0.72],
  6: [0, -0.1, 0, -0.5, 0.95],
};

export default function Helmet() {
  const group = useRef();
  const spin = useRef();
  const { geo, mats } = useMemo(() => {
    const geo = createHelmetGeometry();
    const shell = createFacetMaterial({ origin: [0, 0.12, 1.05], span: 2.7, sheen: 0.3 });
    const crest = createFacetMaterial({ origin: [0, 0.12, 1.05], span: 2.7, doubleSided: false, base: '#5f656d', roughness: 0.5, rim: 0.2 });
    return { geo, mats: [shell, crest] };
  }, []);
  const aspect = useThree((s) => s.viewport.aspect);
  const s = useRef({ x: 1.75, y: 0, z: 0, ry: -0.55, sc: 0, ig: 0 });

  useFrame((state, dt) => {
    const poses = aspect < 0.9 ? NARROW : WIDE;
    const pose = poses[story.station];
    const v = s.current;
    const target = pose ?? [v.x, v.y + 1.5, -4, v.ry, 0];
    // Problem holds the wave part-way: red seams across the face, silver facets
    // behind it, so the low-poly shell stays legible instead of glowing flat.
    const ig = story.station >= 5 ? 1 : story.station === 0 ? story.ignite : story.station === 1 ? 0.34 : Math.max(story.ignite, 0.999);
    v.x = damp(v.x, target[0], 3, dt);
    v.y = damp(v.y, target[1], 3, dt);
    v.z = damp(v.z, target[2], 3, dt);
    v.ry = damp(v.ry, target[3], 2.4, dt);
    v.sc = damp(v.sc, target[4], pose ? 3 : 5, dt);
    v.ig = damp(v.ig, ig, 6, dt);
    const g = group.current;
    g.visible = v.sc > 0.01;
    g.position.set(v.x, v.y, v.z);
    g.scale.setScalar(Math.max(v.sc, 0.0001));
    const t = state.clock.elapsedTime;
    spin.current.rotation.set(
      0.06 + Math.sin(t * 0.4) * 0.03 + story.pointerY * 0.08,
      v.ry + story.pointerX * 0.18 + (story.station === 1 ? Math.sin(t * 0.25) * 0.18 : 0),
      Math.sin(t * 0.3) * 0.015,
    );
    mats.forEach((m) => (m.uniforms.ignite.value = v.ig));
  });

  return (
    <group ref={group}>
      <group ref={spin}>
        <mesh geometry={geo.shell} material={mats[0].material} />
        <mesh geometry={geo.crest} material={mats[1].material} />
      </group>
      <Embers level={s} count={EMBERS} />
    </group>
  );
}

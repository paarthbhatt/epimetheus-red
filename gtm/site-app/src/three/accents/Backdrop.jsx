import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { IcosahedronGeometry } from 'three/webgpu';
import { facetize } from '../facets.js';
import { createFacetMaterial } from '../facetMaterial.js';
import { story } from '../../story.js';
import { damp } from '../damp.js';
import Dust from './Dust.jsx';

// About: a large, dark faceted form turning very slowly at the edge of the hero,
// the low-poly motif from the design system in actual depth. Every so often a
// faint red wave creeps into its seams and recedes: calm vigilance.
export default function Backdrop({ drive }) {
  const mesh = useRef();
  const { geo, fm } = useMemo(
    () => ({
      geo: facetize(new IcosahedronGeometry(2.4, 1), 31),
      fm: createFacetMaterial({ origin: [-2.4, 0.4, 1.2], span: 4.2, base: '#2e3238', rim: 0.22, seamSilver: 0.12, roughness: 0.5 }),
    }),
    [],
  );
  const st = useRef({ lift: 0 });

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const v = st.current;
    v.lift = damp(v.lift, drive.current.exit, 3, dt);
    // 0 -> 0.24 -> 0 over ~18s: the wave only ever reaches the nearest facets
    fm.uniforms.ignite.value = Math.max(0, Math.sin((t / 18) * Math.PI * 2 - 1.2)) * 0.24;
    const m = mesh.current;
    m.position.set(1.9, -0.2 + v.lift * 1.1, -1.4);
    m.rotation.set(0.3 + t * 0.012 + story.pointerY * 0.04, t * 0.03 + story.pointerX * 0.08, 0.1);
  });

  return (
    <>
      <mesh ref={mesh} geometry={geo} material={fm.material} />
      <Dust count={24} spread={[6, 3.6, 2]} center={[0.6, 0, 0.4]} opacity={0.25} seed={29} />
    </>
  );
}

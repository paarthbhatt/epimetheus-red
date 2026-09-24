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
// red wave creeps into its seams and recedes: calm vigilance.
export default function Backdrop({ drive }) {
  const mesh = useRef();
  const { geo, fm } = useMemo(
    () => ({
      geo: facetize(new IcosahedronGeometry(2.4, 1), 31),
      fm: createFacetMaterial({ origin: [-2.4, 0.4, 1.2], span: 4.2, base: '#4a4f57', rim: 0.45, seamSilver: 0.28, roughness: 0.42 }),
    }),
    [],
  );
  const st = useRef({ lift: 0 });

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const v = st.current;
    v.lift = damp(v.lift, drive.current.exit, 3, dt);
    // 0 -> 0.34 -> 0 over ~14s: the wave reaches the nearest third of the facets, then recedes
    fm.uniforms.ignite.value = Math.max(0, Math.sin((t / 14) * Math.PI * 2 - 1.2)) * 0.34;
    const m = mesh.current;
    m.position.set(1.9, -0.2 + Math.sin(t * 0.3) * 0.08 + v.lift * 1.1, -1.4);
    m.rotation.set(0.3 + t * 0.02 + story.pointerY * 0.04, t * 0.06 + story.pointerX * 0.08, 0.1);
  });

  return (
    <>
      <mesh ref={mesh} geometry={geo} material={fm.material} />
      <Dust count={30} spread={[6, 3.6, 2]} center={[0.6, 0, 0.4]} opacity={0.5} seed={29} />
    </>
  );
}

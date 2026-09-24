import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { OctahedronGeometry, PlaneGeometry, RingGeometry, MeshBasicNodeMaterial } from 'three/webgpu';
import { uniform, uv, color, float, smoothstep, length, vec2, pow } from 'three/tsl';
import { facetize } from '../facets.js';
import { createFacetMaterial } from '../facetMaterial.js';
import { story } from '../../story.js';

const PERIOD = 3.6; // seconds per pulse: a resting heartbeat, not an alarm

// Assessment: one calm red signal node beside the final call to action. A faceted
// core that stays ignited, a soft halo that breathes, and a hexagonal ring that
// leaves it once per pulse.
export default function Signal() {
  const node = useRef();
  const rings = useRef([]);
  const built = useMemo(() => {
    const core = facetize(new OctahedronGeometry(0.42, 0), 13);
    const fm = createFacetMaterial({ origin: [0, 0.5, 0.2], span: 0.9, rim: 0.55, seamSilver: 0.2 });
    fm.uniforms.ignite.value = 1;

    const uGlow = uniform(0);
    const d = length(uv().sub(vec2(0.5)));
    const halo = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    halo.colorNode = color('#E8232A');
    halo.opacityNode = pow(float(1).sub(smoothstep(0.0, 0.5, d)), 2.2).mul(uGlow);

    const ringGeo = new RingGeometry(0.96, 1, 6, 1);
    const ringMats = [0, 1].map(() => {
      const u = uniform(0);
      const m = new MeshBasicNodeMaterial({ color: '#E8232A', transparent: true, depthWrite: false });
      m.opacityNode = u;
      return { m, u };
    });
    return { core, fm, halo, uGlow, plane: new PlaneGeometry(3.2, 3.2), ringGeo, ringMats };
  }, []);

  useFrame((state) => {
    const t = state.clock.elapsedTime;
    const beat = 0.5 + 0.5 * Math.sin((t / PERIOD) * Math.PI * 2);
    built.uGlow.value = 0.3 + beat * 0.32;
    const n = node.current;
    n.rotation.set(0.35 + story.pointerY * 0.05, t * 0.25 + story.pointerX * 0.1, 0);
    n.scale.setScalar(1 + beat * 0.08);
    built.ringMats.forEach((r, i) => {
      const u = ((t / PERIOD) + i * 0.5) % 1;
      const ring = rings.current[i];
      ring.scale.setScalar(0.55 + u * 1.1);
      r.u.value = Math.sin(Math.PI * u) * (1 - u) * 0.85;
    });
  });

  return (
    <group>
      <mesh geometry={built.plane} material={built.halo} position={[0, 0, -0.6]} />
      {built.ringMats.map((r, i) => (
        <mesh key={i} ref={(el) => (rings.current[i] = el)} geometry={built.ringGeo} material={r.m} rotation={[0, 0, Math.PI / 6]} />
      ))}
      <mesh ref={node} geometry={built.core} material={built.fm.material} />
    </group>
  );
}

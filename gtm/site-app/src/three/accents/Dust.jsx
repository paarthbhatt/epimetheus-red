import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { InstancedMesh, TetrahedronGeometry, MeshBasicNodeMaterial, Object3D, DynamicDrawUsage } from 'three/webgpu';
import { rng } from '../facets.js';

const tmp = new Object3D();

// Faint silver facet dust drifting through an accent's volume: one instanced draw.
export default function Dust({ count = 36, spread = [5, 3.2, 2.5], center = [0, 0, -0.5], opacity = 0.35, seed = 5 }) {
  const mesh = useRef();
  const { im, seeds } = useMemo(() => {
    const mat = new MeshBasicNodeMaterial({ color: '#8f959d', transparent: true, opacity, depthWrite: false });
    const im = new InstancedMesh(new TetrahedronGeometry(1, 0), mat, count);
    im.instanceMatrix.setUsage(DynamicDrawUsage);
    im.frustumCulled = false;
    const rand = rng(seed);
    const seeds = Array.from({ length: count }, () => ({
      x: (rand() - 0.5) * spread[0],
      y: (rand() - 0.5) * spread[1],
      z: (rand() - 0.5) * spread[2],
      size: 0.012 + rand() * 0.02,
      drift: 0.02 + rand() * 0.04,
      phase: rand() * 10,
    }));
    return { im, seeds };
  }, [count, opacity, seed]); // eslint-disable-line react-hooks/exhaustive-deps

  useFrame((state) => {
    const t = state.clock.elapsedTime;
    const m = mesh.current;
    const h = spread[1];
    for (let i = 0; i < count; i++) {
      const s = seeds[i];
      // slow upward drift, wrapped inside the volume
      const y = ((((s.y + t * s.drift + h / 2) % h) + h) % h) - h / 2;
      tmp.position.set(center[0] + s.x + Math.sin(t * 0.2 + s.phase) * 0.08, center[1] + y, center[2] + s.z);
      tmp.rotation.set(t * 0.3 + s.phase, t * 0.2 + s.phase, 0);
      tmp.scale.setScalar(s.size);
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
    }
    m.instanceMatrix.needsUpdate = true;
  });

  return <primitive ref={mesh} object={im} />;
}

import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import {
  InstancedMesh, OctahedronGeometry, MeshBasicNodeMaterial, AdditiveBlending, Object3D, Color, DynamicDrawUsage,
} from 'three/webgpu';
import { rng } from './facets.js';

const RED = new Color('#E8232A');
const tmp = new Object3D();
const c = new Color();

// A restrained ember field around the ignited helmet: one instanced draw of tiny
// red facets that rise from the cheek guards past the crest. `level` is a ref to
// the helmet's damped ignition; embers only exist once the red signal has passed,
// and they briefly quicken while the wavefront is travelling.
export default function Embers({ level, count = 90 }) {
  const mesh = useRef();
  const { im, seeds } = useMemo(() => {
    const geo = new OctahedronGeometry(1, 0);
    const mat = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending });
    const im = new InstancedMesh(geo, mat, count);
    im.instanceMatrix.setUsage(DynamicDrawUsage);
    im.frustumCulled = false;
    const rand = rng(41);
    const seeds = Array.from({ length: count }, (_, i) => {
      im.setColorAt(i, c.setRGB(0, 0, 0));
      return {
        a: rand() * Math.PI * 2,
        r: 0.75 + rand() * 0.55,
        y: -1.05 + rand() * 0.5,
        rise: 2.3 + rand() * 0.9,
        speed: 0.05 + rand() * 0.07,
        phase: rand(),
        size: 0.009 + rand() * 0.018,
        spin: rand() * 6,
      };
    });
    return { im, seeds };
  }, [count]);
  const clock = useRef(0);

  useFrame((state, dt) => {
    const ig = level.current.ig;
    const m = mesh.current;
    m.visible = ig > 0.02;
    if (!m.visible) return;
    const burst = Math.sin(Math.PI * Math.min(1, ig)) * (ig < 0.98 ? 1 : 0);
    clock.current += Math.min(dt, 0.1) * (1 + burst * 2.2);
    const t = clock.current;
    const wall = state.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const s = seeds[i];
      const u = (s.phase + t * s.speed) % 1;
      const ang = s.a + u * 0.7 + Math.sin(wall * 0.6 + s.spin) * 0.08;
      const r = s.r + u * 0.55;
      tmp.position.set(Math.sin(ang) * r * 0.85, s.y + u * s.rise, Math.cos(ang) * r * 0.75);
      tmp.rotation.set(wall * 0.8 + s.spin, wall * 0.5 + s.spin, 0);
      const life = Math.sin(Math.PI * u);
      const flick = 0.7 + 0.3 * Math.sin(wall * 5 + s.spin * 3);
      const b = ig * life * flick;
      tmp.scale.setScalar(s.size * (0.35 + 0.65 * life));
      tmp.updateMatrix();
      m.setMatrixAt(i, tmp.matrix);
      m.setColorAt(i, c.copy(RED).multiplyScalar(b * (1.6 + burst * 1.4)));
    }
    m.instanceMatrix.needsUpdate = true;
    m.instanceColor.needsUpdate = true;
  });

  return <primitive ref={mesh} object={im} />;
}

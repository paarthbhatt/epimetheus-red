import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { MeshBasicNodeMaterial } from 'three/webgpu';
import {
  attribute, float, vec3, color, smoothstep, abs, min, fract, time, fwidth, pow, dot, saturate, normalView, positionViewDirection, mix,
} from 'three/tsl';
import { createHelmetGeometry } from '../helmetGeometry.js';
import { story } from '../../story.js';
import { damp } from '../damp.js';

// Seams only: the facet edges of the brand helmet drawn as hairlines, with one
// slow red scan line climbing the shell. Reads as a watermark, not an object.
function wireMaterial(strength) {
  const aBary = attribute('aBary', 'vec3');
  const aFacet = attribute('aFacet', 'vec3');
  const edge = min(min(aBary.x, aBary.y), aBary.z);
  const seam = float(1).sub(smoothstep(0.0, fwidth(edge).mul(1.3), edge));
  const scanY = fract(time.mul(0.06)).mul(3.4).sub(1.5);
  const scan = float(1).sub(smoothstep(0.0, 0.1, abs(aFacet.y.sub(scanY))));
  const fres = pow(float(1).sub(saturate(abs(dot(normalView, positionViewDirection)))), 2);
  const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  m.colorNode = mix(vec3(0.74, 0.77, 0.82), color('#E8232A'), scan.mul(0.8));
  m.opacityNode = seam.mul(float(strength).add(scan.mul(0.22))).add(fres.mul(0.035));
  return m;
}

export default function HelmetMark({ drive }) {
  const spin = useRef();
  const { geo, shell, crest } = useMemo(
    () => ({ geo: createHelmetGeometry(), shell: wireMaterial(0.13), crest: wireMaterial(0.09) }),
    [],
  );
  const st = useRef({ lift: 0 });

  useFrame((state, dt) => {
    const v = st.current;
    v.lift = damp(v.lift, drive.current.exit, 3, dt);
    const t = state.clock.elapsedTime;
    const s = spin.current;
    s.position.set(0.3, -0.05 + v.lift * 0.9, 0);
    s.rotation.set(0.1 + story.pointerY * 0.05, -0.6 + t * 0.07 + story.pointerX * 0.12, Math.sin(t * 0.2) * 0.02);
  });

  return (
    <group ref={spin} scale={1.25}>
      <mesh geometry={geo.shell} material={shell} />
      <mesh geometry={geo.crest} material={crest} />
    </group>
  );
}

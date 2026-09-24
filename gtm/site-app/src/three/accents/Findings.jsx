import { useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import {
  InstancedMesh, OctahedronGeometry, PlaneGeometry, BufferGeometry, Float32BufferAttribute, LineSegments,
  LineBasicNodeMaterial, MeshBasicNodeMaterial, Object3D, DynamicDrawUsage, Vector3,
} from 'three/webgpu';
import { uv, color, float, smoothstep, abs, uniform } from 'three/tsl';
import { rng } from '../facets.js';
import { story } from '../../story.js';
import { damp } from '../damp.js';

const COUNT = 46;
const SPREAD = [5.2, 3.6, 1.6];
const FINDINGS = 7; // nodes that carry a finding: they pulse red in turn
const PERIOD = 7; // seconds for the pulse to visit every finding once
const SWEEP = 9; // seconds for the scan line to climb the field
const tmp = new Object3D();

// Research: a dim graph of surfaces and the edges between them, with a handful of
// findings pulsing red one after another and a slow scan line climbing the field.
// Reads as disclosures being traced across a system, not as an object.
export default function Findings({ drive }) {
  const group = useRef();
  const built = useMemo(() => {
    const rand = rng(41);
    const pts = Array.from({ length: COUNT }, () => new Vector3(
      (rand() - 0.5) * SPREAD[0],
      (rand() - 0.5) * SPREAD[1],
      (rand() - 0.5) * SPREAD[2],
    ));
    // each node links to its two nearest neighbours
    const seen = new Set();
    const seg = [];
    pts.forEach((p, i) => {
      pts
        .map((q, j) => [j, p.distanceToSquared(q)])
        .filter(([j]) => j !== i)
        .sort((a, b) => a[1] - b[1])
        .slice(0, 2)
        .forEach(([j]) => {
          const k = i < j ? `${i}-${j}` : `${j}-${i}`;
          if (seen.has(k)) return;
          seen.add(k);
          seg.push(p.x, p.y, p.z, pts[j].x, pts[j].y, pts[j].z);
        });
    });
    const lineGeo = new BufferGeometry();
    lineGeo.setAttribute('position', new Float32BufferAttribute(seg, 3));
    const lines = new LineSegments(lineGeo, new LineBasicNodeMaterial({ color: '#6a7078', transparent: true, opacity: 0.5, depthWrite: false }));

    const geo = new OctahedronGeometry(1, 0);
    const dots = new InstancedMesh(geo, new MeshBasicNodeMaterial({ color: '#b4bac2', transparent: true, opacity: 0.7, depthWrite: false }), COUNT);
    const reds = new InstancedMesh(geo, new MeshBasicNodeMaterial({ color: '#E8232A', transparent: true, opacity: 0.95, depthWrite: false }), FINDINGS);
    dots.instanceMatrix.setUsage(DynamicDrawUsage);
    reds.instanceMatrix.setUsage(DynamicDrawUsage);
    dots.frustumCulled = reds.frustumCulled = false;
    const sizes = pts.map(() => 0.022 + rand() * 0.02);
    const hits = Array.from({ length: FINDINGS }, (_, i) => Math.floor(((i + rand() * 0.8) / FINDINGS) * COUNT));

    // scan line: a soft horizontal red band, brightest at its centre
    const uScan = uniform(0);
    const band = float(1).sub(smoothstep(0.0, 0.5, abs(uv().y.sub(0.5))));
    const edgeFade = smoothstep(0.0, 0.25, uv().x).mul(smoothstep(1.0, 0.75, uv().x));
    const scanMat = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    scanMat.colorNode = color('#E8232A');
    scanMat.opacityNode = band.mul(band).mul(edgeFade).mul(uScan);
    return { pts, lines, dots, reds, sizes, hits, scanGeo: new PlaneGeometry(SPREAD[0] * 1.1, 0.16), scanMat, uScan };
  }, []);
  const scan = useRef();
  const st = useRef({ lift: 0 });

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const v = st.current;
    v.lift = damp(v.lift, drive.current.exit, 3, dt);
    const g = group.current;
    g.position.set(0.5, 0.1 + v.lift * 0.9, -0.4);
    g.rotation.set(0.12 + story.pointerY * 0.05, -0.35 + Math.sin(t * 0.08) * 0.22 + story.pointerX * 0.1, 0);

    const scanY = ((t / SWEEP) % 1) * SPREAD[1] * 1.2 - SPREAD[1] * 0.6;
    scan.current.position.y = scanY;
    built.uScan.value = 0.28;

    const { pts, dots, reds, sizes, hits } = built;
    for (let i = 0; i < COUNT; i++) {
      const p = pts[i];
      // nodes the scan line passes flare briefly
      const near = Math.max(0, 1 - Math.abs(p.y - scanY) / 0.35);
      tmp.position.set(p.x, p.y + Math.sin(t * 0.3 + i) * 0.04, p.z);
      tmp.rotation.set(t * 0.2 + i, t * 0.3 + i, 0);
      tmp.scale.setScalar(sizes[i] * (1 + near * 0.8));
      tmp.updateMatrix();
      dots.setMatrixAt(i, tmp.matrix);
    }
    dots.instanceMatrix.needsUpdate = true;
    const phase = (t / PERIOD) * FINDINGS;
    hits.forEach((h, k) => {
      // each finding breathes, and swells when the pulse reaches it
      const d = (((phase - k) % FINDINGS) + FINDINGS) % FINDINGS;
      const beat = Math.exp(-d * 2.2);
      const p = pts[h];
      tmp.position.set(p.x, p.y + Math.sin(t * 0.3 + h) * 0.04, p.z);
      tmp.rotation.set(t * 0.4 + k, t * 0.5 + k, 0);
      tmp.scale.setScalar(0.045 * (1 + 0.15 * Math.sin(t * 1.5 + k) + beat * 0.9));
      tmp.updateMatrix();
      reds.setMatrixAt(k, tmp.matrix);
    });
    reds.instanceMatrix.needsUpdate = true;
  });

  return (
    <group ref={group}>
      <primitive object={built.lines} />
      <primitive object={built.dots} />
      <primitive object={built.reds} />
      <mesh ref={scan} geometry={built.scanGeo} material={built.scanMat} />
    </group>
  );
}

import { useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
// Deep imports keep drei's barrel (and its WebGL-only helpers) out of the bundle.
import { Html } from '@react-three/drei/web/Html.js';
import {
  OctahedronGeometry, IcosahedronGeometry, BufferGeometry, Float32BufferAttribute, Line,
  LineBasicNodeMaterial, LineDashedNodeMaterial, MeshBasicNodeMaterial, QuadraticBezierCurve3,
  TubeGeometry, Vector3, AdditiveBlending,
} from 'three/webgpu';
import { uniform, uv, color, float, smoothstep, abs, fract, time, select } from 'three/tsl';
import { facetize } from './facets.js';
import { createFacetMaterial } from './facetMaterial.js';
import { GRAPH_NODES, GRAPH_EDGES, ATTACK_PATH } from '../content.js';
import { story } from '../story.js';
import { damp } from './damp.js';

const byId = Object.fromEntries(GRAPH_NODES.map((n) => [n.id, n]));
const pathIndex = Object.fromEntries(
  [ATTACK_PATH[0][0], ...ATTACK_PATH.map((e) => e[1])].map((id, i) => [id, i]),
);

export function curveBetween(a, b, lift = 0.5) {
  const va = new Vector3(...a);
  const vb = new Vector3(...b);
  const mid = va.clone().add(vb).multiplyScalar(0.5).add(new Vector3(0, lift, 0.4));
  return new QuadraticBezierCurve3(va, mid, vb);
}

// Red tube that draws itself from 0..progress along its length, with a bright head,
// then carries a repeating signal pulse once the whole path is traced.
export function traceMaterial(offset) {
  const uProg = uniform(0);
  const uDone = uniform(0);
  const x = uv().x;
  const visible = select(x.lessThan(uProg), float(1), float(0));
  const head = float(1).sub(smoothstep(0.0, 0.1, uProg.sub(x)));
  const pulse = float(1).sub(smoothstep(0.0, 0.05, abs(fract(time.mul(0.28).add(offset)).sub(x))));
  const m = new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending });
  m.colorNode = color('#E8232A').mul(head.mul(3.5).add(1.1).add(pulse.mul(uDone).mul(4)));
  m.opacityNode = visible;
  return { m, uProg, uDone };
}

export default function AttackGraph() {
  const group = useRef();
  const labels = useRef([]);
  const aspect = useThree((s) => s.viewport.aspect);

  const built = useMemo(() => {
    const pathNodeGeo = facetize(new OctahedronGeometry(0.2, 0), 5);
    const ctxNodeGeo = facetize(new IcosahedronGeometry(0.12, 0), 9);
    const nodes = GRAPH_NODES.map((n) => {
      const onPath = n.id in pathIndex;
      const fm = createFacetMaterial({ origin: [0, 0.3, 0], span: 0.45, rim: onPath ? 0.6 : 0.4, seamSilver: onPath ? 0.3 : 0.15, base: onPath ? '#9aa0a8' : '#5b6068' });
      return { ...n, onPath, fm, geo: onPath ? pathNodeGeo : ctxNodeGeo };
    });
    const edges = GRAPH_EDGES.map(([s, d, rel]) => {
      const pts = curveBetween(byId[s].pos, byId[d].pos, 0.25).getPoints(24);
      const g = new BufferGeometry().setFromPoints(pts);
      const missing = rel === 'requires';
      const m = missing
        ? new LineDashedNodeMaterial({ color: '#4a4f57', dashSize: 0.08, gapSize: 0.08, transparent: true, opacity: 0.8 })
        : new LineBasicNodeMaterial({ color: '#3a3f47', transparent: true, opacity: 0.8 });
      const line = new Line(g, m);
      if (missing) line.computeLineDistances();
      return line;
    });
    const traces = ATTACK_PATH.map(([s, d], i) => {
      const tube = new TubeGeometry(curveBetween(byId[s].pos, byId[d].pos, 0.55), 72, 0.022, 6, false);
      return { tube, ...traceMaterial(i * 0.25) };
    });
    return { nodes, edges, traces, pathNodeGeo, ctxNodeGeo };
  }, []);

  const st = useRef({ w: 0, trace: 0 });

  useFrame((state, dt) => {
    const v = st.current;
    const active = story.station === 4;
    v.w = damp(v.w, active ? 1 : 0, active ? 2.5 : 6, dt);
    v.trace = damp(v.trace, active ? story.trace : 0, 5, dt);
    const g = group.current;
    g.visible = v.w > 0.01;
    labels.current.forEach((el) => el && (el.style.opacity = String(Math.max(0, (v.w - 0.6) / 0.4))));
    if (!g.visible) return;
    const narrow = aspect < 0.9;
    g.position.set(narrow ? 0 : 1.25, narrow ? 1.3 : 0, narrow ? -1 : 0);
    g.scale.setScalar(Math.max(v.w, 0.0001) * (narrow ? 0.34 : 0.6));
    const t = state.clock.elapsedTime;
    g.rotation.set(0.12 + story.pointerY * 0.06, -0.22 + Math.sin(t * 0.15) * 0.08 + story.pointerX * 0.15, 0);

    const segs = ATTACK_PATH.length;
    const p = v.trace * segs;
    built.traces.forEach((tr, i) => {
      tr.uProg.value = Math.min(1, Math.max(0, p - i));
      tr.uDone.value = v.trace > 0.98 ? 1 : 0;
    });
    built.nodes.forEach((n, i) => {
      const k = pathIndex[n.id];
      const lit = k === undefined ? 0 : Math.min(1, Math.max(0, (p - k + 0.15) / 0.3));
      n.fm.uniforms.ignite.value = lit;
      labels.current[i]?.classList.toggle('lit', lit > 0.5);
    });
  });

  return (
    <group ref={group}>
      {built.edges.map((l, i) => (
        <primitive key={`e${i}`} object={l} />
      ))}
      {built.traces.map((tr, i) => (
        <mesh key={`t${i}`} geometry={tr.tube} material={tr.m} renderOrder={2} />
      ))}
      {built.nodes.map((n, i) => (
        <group key={n.id} position={n.pos}>
          <mesh geometry={n.geo} material={n.fm.material} />
          {(n.onPath || aspect >= 0.9) && (
            <Html center position={[0, n.onPath ? -0.42 : -0.3, 0]} zIndexRange={[5, 0]} pointerEvents="none">
              <span
                ref={(el) => (labels.current[i] = el)}
                className={`graph-label${n.onPath ? ' on-path' : ''}`}
                style={{ opacity: 0 }}
              >
                {n.label}
              </span>
            </Html>
          )}
        </group>
      ))}
    </group>
  );
}

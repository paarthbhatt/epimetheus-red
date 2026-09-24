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

// Label placement per node: [side, anchor]. Labels sit above or below their node and
// grow inward (start = text runs right from the node, end = text ends at the node), so
// the outermost labels never extend past the outermost nodes.
const LABEL = {
  'finding:prompt-injection': ['up', 'start'],
  'policy:system-prompt': ['down', 'mid'],
  model: ['up', 'mid'],
  'tool:refund': ['down', 'mid'],
  'data:accounts-db': ['down', 'end'],
  'permission:refund-approval': ['down', 'mid'],
  'endpoint:chat': ['up', 'mid'],
  'data:api-key': ['up', 'mid'],
  'endpoint:account': ['down', 'end'],
  'permission:account-authz': ['up', 'end'],
  'endpoint:calculate': ['down', 'start'],
};

// Below this width the section stacks (styles.css, max-width: 900px): the graph sits
// above the copy and shows the attack path only.
const NARROW = 900;
// Below this scale (CSS px per graph unit) neighbouring labels cannot clear each other.
const LABEL_MIN_PX_PER_UNIT = 36;

function bounds(nodes) {
  const xs = nodes.map((n) => n.pos[0]);
  const ys = nodes.map((n) => n.pos[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  return { w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
}
const BOUNDS_ALL = bounds(GRAPH_NODES);
const BOUNDS_PATH = bounds(GRAPH_NODES.filter((n) => n.id in pathIndex));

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

// Free screen space for the graph, in CSS px: right of the copy column on wide
// layouts, above the stacked copy on narrow ones, always clear of the header.
function freeRect(W, H, narrow) {
  const copy = document.querySelector('.graph-copy')?.getBoundingClientRect();
  const top = (document.querySelector('.site-header')?.getBoundingClientRect().bottom ?? 0) + 24;
  if (narrow) return { l: 20, r: W - 20, t: top, b: Math.min(H, copy?.top ?? H) - 20 };
  const pad = Math.min(120, Math.max(40, W * 0.08));
  return { l: (copy?.right ?? W * 0.4) + 48, r: W - pad, t: top, b: H - 64 };
}

// Scale and centre (world units at z = 0) that fit the node bounds into the free rect.
// Labels are DOM text of fixed px size, so their height is reserved in px above and
// below (plus a node radius each way); horizontally they grow inward (LABEL) and need
// only a small allowance.
function fitToFreeSpace({ size, camera }, narrow) {
  const { width: W, height: H } = size;
  const rect = freeRect(W, H, narrow);
  const unit = H / (2 * camera.position.z * Math.tan((camera.fov * Math.PI) / 360));
  const b = narrow ? BOUNDS_PATH : BOUNDS_ALL;
  const fitW = (rect.r - rect.l - 24) / (b.w * unit);
  const fitH = (rect.b - rect.t - 56) / ((b.h + 0.6) * unit);
  return {
    unit,
    // 0.9 leaves room for perspective and the slow sway of the group.
    s: Math.max(0.05, Math.min(fitW, fitH, 0.62) * 0.9),
    x: ((rect.l + rect.r) / 2 - W / 2) / unit,
    y: (H / 2 - (rect.t + rect.b) / 2) / unit,
  };
}

export default function AttackGraph() {
  const group = useRef();
  const labels = useRef([]);
  const narrow = useThree((s) => s.size.width <= NARROW);

  const built = useMemo(() => {
    const pathNodeGeo = facetize(new OctahedronGeometry(0.2, 0), 5);
    const ctxNodeGeo = facetize(new IcosahedronGeometry(0.12, 0), 9);
    const nodes = GRAPH_NODES.map((n) => {
      const onPath = n.id in pathIndex;
      const fm = createFacetMaterial({ origin: [0, 0.3, 0], span: 0.45, rim: onPath ? 0.6 : 0.4, seamSilver: onPath ? 0.3 : 0.15, base: onPath ? '#9aa0a8' : '#5b6068' });
      return { ...n, onPath, fm, geo: onPath ? pathNodeGeo : ctxNodeGeo };
    });
    const edges = GRAPH_EDGES.map(([s, d, rel]) => {
      const onPath = s in pathIndex && d in pathIndex;
      const pts = curveBetween(byId[s].pos, byId[d].pos, 0.25).getPoints(24);
      const g = new BufferGeometry().setFromPoints(pts);
      const missing = rel === 'requires';
      const m = missing
        ? new LineDashedNodeMaterial({ color: '#4a4f57', dashSize: 0.08, gapSize: 0.08, transparent: true, opacity: 0.8 })
        : new LineBasicNodeMaterial({ color: '#3a3f47', transparent: true, opacity: 0.8 });
      const line = new Line(g, m);
      if (missing) line.computeLineDistances();
      return { line, onPath };
    });
    const traces = ATTACK_PATH.map(([s, d], i) => {
      const tube = new TubeGeometry(curveBetween(byId[s].pos, byId[d].pos, 0.55), 72, 0.022, 6, false);
      return { tube, ...traceMaterial(i * 0.25) };
    });
    return { nodes, edges, traces, pathNodeGeo, ctxNodeGeo };
  }, []);

  const st = useRef({ w: 0, trace: 0, fit: null });

  useFrame((state, dt) => {
    const v = st.current;
    const active = story.station === 4;
    v.w = damp(v.w, active ? 1 : 0, active ? 2.5 : 6, dt);
    v.trace = damp(v.trace, active ? story.trace : 0, 5, dt);
    const g = group.current;
    g.visible = v.w > 0.01;
    if (!g.visible) return;
    const f = fitToFreeSpace(state, narrow);
    v.fit = v.fit ?? f;
    ['s', 'x', 'y'].forEach((k) => (v.fit[k] = damp(v.fit[k], f[k], 8, dt)));
    // Short stacked layouts (small phones) leave too little room above the copy for
    // readable labels; the graph then shows its nodes alone, and the path list names them.
    const roomy = v.fit.s * f.unit >= LABEL_MIN_PX_PER_UNIT;
    const alpha = roomy ? Math.max(0, (v.w - 0.6) / 0.4) : 0;
    labels.current.forEach((el) => el && (el.style.opacity = String(alpha)));
    const s = Math.max(v.w, 0.0001) * v.fit.s;
    const b = narrow ? BOUNDS_PATH : BOUNDS_ALL;
    g.position.set(v.fit.x - b.cx * s, v.fit.y - b.cy * s, 0);
    g.scale.setScalar(s);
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
      {built.edges.map((e, i) => (
        <primitive key={`e${i}`} object={e.line} visible={e.onPath || !narrow} />
      ))}
      {built.traces.map((tr, i) => (
        <mesh key={`t${i}`} geometry={tr.tube} material={tr.m} renderOrder={2} />
      ))}
      {built.nodes.map((n, i) => {
        const [side, anchor] = LABEL[n.id];
        const r = n.onPath ? 0.28 : 0.18;
        return (
          <group key={n.id} position={n.pos} visible={n.onPath || !narrow}>
            <mesh geometry={n.geo} material={n.fm.material} />
            {(n.onPath || !narrow) && (
              <Html position={[0, side === 'up' ? r : -r, 0]} zIndexRange={[5, 0]} pointerEvents="none">
                <span
                  ref={(el) => (labels.current[i] = el)}
                  className={`graph-label ${side} ${anchor}${n.onPath ? ' on-path' : ''}`}
                  style={{ opacity: 0 }}
                >
                  {n.label}
                </span>
              </Html>
            )}
          </group>
        );
      })}
    </group>
  );
}

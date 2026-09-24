import { useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Html } from '@react-three/drei/web/Html.js';
import { OctahedronGeometry, IcosahedronGeometry, BufferGeometry, Line, LineBasicNodeMaterial, LineDashedNodeMaterial, TubeGeometry } from 'three/webgpu';
import { facetize } from '../facets.js';
import { createFacetMaterial } from '../facetMaterial.js';
import { curveBetween, traceMaterial } from '../AttackGraph.jsx';
import { GRAPH_NODES, GRAPH_EDGES, ATTACK_PATH } from '../../content.js';
import { story } from '../../story.js';
import { damp } from '../damp.js';

// How it works: the SupportBot attack path from the platform graph manifest
// (same nodes, edges and path as the Home graph and the SVG figure below it),
// laid out as a descending diagonal. It sits in a sticky column beside the five
// chain steps; story.walk (0..1, written by the page) says how far the reader has
// got, and each node lights as its step arrives. The finding is lit on arrival.
// Traced rails carry a travelling pulse so the lit chain reads as live.
const LAYOUT = {
  'finding:prompt-injection': [-2.1, 1.5, 0.2],
  'policy:system-prompt': [-1.05, 0.75, -0.35],
  model: [0, 0, 0.3],
  'tool:refund': [1.05, -0.75, -0.2],
  'data:accounts-db': [2.1, -1.5, 0.25],
  'endpoint:chat': [0.75, 1.25, -1.3],
  'data:api-key': [1.95, 1.55, -2.1],
  'permission:refund-approval': [0.15, -1.85, -1.1],
  'endpoint:account': [2.9, -0.45, -1.7],
  'permission:account-authz': [3.3, 0.65, -2.6],
};
// The same graph for a tall canvas (the sticky column): the path zig-zags down.
const LAYOUT_TALL = {
  'finding:prompt-injection': [-0.85, 1.95, 0.2],
  'policy:system-prompt': [0.35, 1.0, -0.3],
  model: [-0.45, 0, 0.3],
  'tool:refund': [0.5, -1.0, -0.2],
  'data:accounts-db': [-0.3, -1.95, 0.25],
  'endpoint:chat': [1.45, 0.45, -1.2],
  'data:api-key': [1.7, 1.55, -2.0],
  'permission:refund-approval': [1.5, -1.65, -1.0],
  'endpoint:account': [-1.55, -1.35, -1.6],
  'permission:account-authz': [-1.9, -0.25, -2.4],
};
const PATH_IDS = [ATTACK_PATH[0][0], ...ATTACK_PATH.map((e) => e[1])];
const pathIndex = Object.fromEntries(PATH_IDS.map((id, i) => [id, i]));
const START = 0.07; // the finding is lit on arrival; scrolling carries the rest

export default function AttackPath({ drive }) {
  const group = useRef();
  const labels = useRef([]);
  const meshes = useRef([]);
  const size = useThree((s) => s.viewport);
  const tall = size.aspect < 1.1;

  const built = useMemo(() => {
    const L = tall ? LAYOUT_TALL : LAYOUT;
    const pathGeo = facetize(new OctahedronGeometry(0.2, 0), 5);
    const ctxGeo = facetize(new IcosahedronGeometry(0.11, 0), 9);
    const nodes = GRAPH_NODES.filter((n) => L[n.id]).map((n) => {
      const onPath = n.id in pathIndex;
      const fm = createFacetMaterial({
        origin: [0, 0.3, 0],
        span: 0.45,
        rim: onPath ? 0.75 : 0.5,
        seamSilver: onPath ? 0.4 : 0.22,
        base: onPath ? '#aab0b8' : '#666c74',
      });
      return { ...n, pos: L[n.id], onPath, fm, geo: onPath ? pathGeo : ctxGeo };
    });
    const edges = GRAPH_EDGES.filter(([s, d]) => L[s] && L[d] && !(s in pathIndex && d in pathIndex)).map(([s, d, rel]) => {
      const g = new BufferGeometry().setFromPoints(curveBetween(L[s], L[d], 0.2).getPoints(20));
      const missing = rel === 'requires';
      const m = missing
        ? new LineDashedNodeMaterial({ color: '#E8232A', dashSize: 0.07, gapSize: 0.07, transparent: true, opacity: 0.7 })
        : new LineBasicNodeMaterial({ color: '#4a5058', transparent: true, opacity: 0.9 });
      const line = new Line(g, m);
      if (missing) line.computeLineDistances();
      return line;
    });
    const rails = ATTACK_PATH.map(([s, d]) => {
      const g = new BufferGeometry().setFromPoints(curveBetween(L[s], L[d], 0.3).getPoints(24));
      return new Line(g, new LineBasicNodeMaterial({ color: '#5a606a', transparent: true, opacity: 0.9 }));
    });
    const traces = ATTACK_PATH.map(([s, d], i) => ({
      tube: new TubeGeometry(curveBetween(L[s], L[d], 0.3), 64, 0.02, 6, false),
      ...traceMaterial(i * 0.25),
    }));
    return { nodes, edges, rails, traces };
  }, [tall]);

  const st = useRef({ trace: 0 });

  useFrame((state, dt) => {
    const v = st.current;
    const want = story.walk >= 0 ? Math.max(START, story.walk) : Math.min(1, START + drive.current.exit * 1.6);
    v.trace = damp(v.trace, want, 2.2, dt);
    const g = group.current;
    // fit the diagonal (plus its labels) to the canvas width
    g.scale.setScalar(tall ? Math.min(1, size.width / 4.6, size.height / 5.2) : Math.min(1, size.width / 7.4));
    const t = state.clock.elapsedTime;
    g.rotation.set(0.1 + Math.sin(t * 0.17) * 0.04 + story.pointerY * 0.05, -0.28 + Math.sin(t * 0.12) * 0.12 + story.pointerX * 0.1, 0);

    const segs = ATTACK_PATH.length;
    const p = v.trace * segs;
    built.traces.forEach((tr, i) => {
      tr.uProg.value = Math.min(1, Math.max(0, p - i));
      tr.uDone.value = 1; // pulse runs along whatever is traced
    });
    built.nodes.forEach((n, i) => {
      const k = pathIndex[n.id];
      const lit = k === undefined ? 0 : Math.min(1, Math.max(0, (p - k + 0.15) / 0.3));
      n.fm.uniforms.ignite.value = lit;
      const m = meshes.current[i];
      if (m) {
        // every node turns slowly; lit path nodes breathe
        m.rotation.set(Math.sin(t * 0.4 + i) * 0.3, t * (n.onPath ? 0.5 : 0.25) + i, 0);
        m.scale.setScalar(1 + lit * (0.12 + Math.sin(t * 2.2 + i) * 0.06));
      }
      labels.current[i]?.classList.toggle('lit', lit > 0.5);
    });
  });

  return (
    <group ref={group} position={tall ? [0, 0.05, 0] : [-0.3, 0.05, 0]}>
      {built.edges.map((l, i) => (
        <primitive key={`e${i}`} object={l} />
      ))}
      {built.rails.map((l, i) => (
        <primitive key={`r${i}`} object={l} />
      ))}
      {built.traces.map((tr, i) => (
        <mesh key={`t${i}`} geometry={tr.tube} material={tr.m} renderOrder={2} />
      ))}
      {built.nodes.map((n, i) => (
        <group key={n.id} position={n.pos}>
          <mesh ref={(el) => (meshes.current[i] = el)} geometry={n.geo} material={n.fm.material} />
          {n.onPath && (
            <Html center position={[0, -0.4, 0]} zIndexRange={[5, 0]} pointerEvents="none">
              <span ref={(el) => (labels.current[i] = el)} className="graph-label on-path">
                {n.label}
              </span>
            </Html>
          )}
        </group>
      ))}
    </group>
  );
}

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
// laid out as a descending diagonal so it fits beside the page headline.
// The signal starts on the finding and is carried node by node as the reader scrolls.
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
const PATH_IDS = [ATTACK_PATH[0][0], ...ATTACK_PATH.map((e) => e[1])];
const pathIndex = Object.fromEntries(PATH_IDS.map((id, i) => [id, i]));
const START = 0.07; // the finding is lit on arrival; scrolling carries the rest

export default function AttackPath({ drive }) {
  const group = useRef();
  const labels = useRef([]);
  const size = useThree((s) => s.viewport);

  const built = useMemo(() => {
    const pathGeo = facetize(new OctahedronGeometry(0.2, 0), 5);
    const ctxGeo = facetize(new IcosahedronGeometry(0.11, 0), 9);
    const nodes = GRAPH_NODES.filter((n) => LAYOUT[n.id]).map((n) => {
      const onPath = n.id in pathIndex;
      const fm = createFacetMaterial({
        origin: [0, 0.3, 0],
        span: 0.45,
        rim: onPath ? 0.6 : 0.35,
        seamSilver: onPath ? 0.3 : 0.12,
        base: onPath ? '#9aa0a8' : '#4f545b',
      });
      return { ...n, pos: LAYOUT[n.id], onPath, fm, geo: onPath ? pathGeo : ctxGeo };
    });
    const edges = GRAPH_EDGES.filter(([s, d]) => LAYOUT[s] && LAYOUT[d] && !(s in pathIndex && d in pathIndex)).map(([s, d, rel]) => {
      const g = new BufferGeometry().setFromPoints(curveBetween(LAYOUT[s], LAYOUT[d], 0.2).getPoints(20));
      const missing = rel === 'requires';
      const m = missing
        ? new LineDashedNodeMaterial({ color: '#E8232A', dashSize: 0.07, gapSize: 0.07, transparent: true, opacity: 0.4 })
        : new LineBasicNodeMaterial({ color: '#30353c', transparent: true, opacity: 0.9 });
      const line = new Line(g, m);
      if (missing) line.computeLineDistances();
      return line;
    });
    const rails = ATTACK_PATH.map(([s, d]) => {
      const g = new BufferGeometry().setFromPoints(curveBetween(LAYOUT[s], LAYOUT[d], 0.3).getPoints(24));
      return new Line(g, new LineBasicNodeMaterial({ color: '#3a3f47', transparent: true, opacity: 0.9 }));
    });
    const traces = ATTACK_PATH.map(([s, d], i) => ({
      tube: new TubeGeometry(curveBetween(LAYOUT[s], LAYOUT[d], 0.3), 64, 0.02, 6, false),
      ...traceMaterial(i * 0.25),
    }));
    return { nodes, edges, rails, traces };
  }, []);

  const st = useRef({ trace: 0 });

  useFrame((state, dt) => {
    const v = st.current;
    const want = Math.min(1, START + drive.current.exit * 1.6);
    v.trace = damp(v.trace, want, 2.2, dt);
    const g = group.current;
    // fit the diagonal (plus its labels) to the canvas width
    g.scale.setScalar(Math.min(1, size.width / 7.4));
    const t = state.clock.elapsedTime;
    g.rotation.set(0.1 + story.pointerY * 0.05, -0.28 + Math.sin(t * 0.12) * 0.06 + story.pointerX * 0.1, 0);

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
    <group ref={group} position={[-0.3, 0.05, 0]}>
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
          <mesh geometry={n.geo} material={n.fm.material} />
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

// The SupportBot security graph as an SVG diagram (How it works page). The attack
// path draws itself as the figure scrolls through the viewport (CSS scroll-driven
// animation where supported, fully drawn otherwise). Subset of DEMO_MANIFEST.
const N = {
  finding: { x: 100, y: 220, kind: 'finding', id: 'prompt-injection' },
  policy: { x: 300, y: 220, kind: 'policy', id: 'system-prompt' },
  model: { x: 500, y: 220, kind: 'model', id: 'supportbot-llm' },
  tool: { x: 700, y: 220, kind: 'tool', id: 'refund' },
  data: { x: 900, y: 220, kind: 'data', id: 'accounts-db' },
  chat: { x: 500, y: 80, kind: 'endpoint', id: '/chat' },
  key: { x: 700, y: 80, kind: 'data', id: 'api-key' },
  perm: { x: 700, y: 360, kind: 'permission', id: 'refund-approval' },
  account: { x: 900, y: 360, kind: 'endpoint', id: '/account/{id}' },
};
const PATH = [
  ['finding', 'policy', 'overrides'],
  ['policy', 'model', 'governs'],
  ['model', 'tool', 'controls'],
  ['tool', 'data', 'accesses'],
];
const CONTEXT = [
  ['model', 'chat', 'serves'],
  ['chat', 'key', 'exposes'],
  ['account', 'data', 'accesses'],
];
const W = 150;
const H = 50;

function edge(a, b) {
  const A = N[a];
  const B = N[b];
  if (A.y === B.y) return `M${A.x + W / 2} ${A.y}H${B.x - W / 2}`;
  if (A.x === B.x) return `M${A.x} ${A.y + (B.y > A.y ? H / 2 : -H / 2)}V${B.y + (B.y > A.y ? -H / 2 : H / 2)}`;
  return `M${A.x + W / 2} ${A.y}H${B.x - W / 2}`;
}

function Node({ k, onPath }) {
  const n = N[k];
  const x = n.x - W / 2;
  const y = n.y - H / 2;
  const c = 8;
  return (
    <g className={`g-node${onPath ? ' on-path' : ''}${k === 'perm' ? ' missing' : ''}`}>
      <polygon points={`${x + c},${y} ${x + W},${y} ${x + W},${y + H - c} ${x + W - c},${y + H} ${x},${y + H} ${x},${y + c}`} />
      <text x={n.x} y={n.y - 5} className="g-kind">
        {n.kind}
      </text>
      <text x={n.x} y={n.y + 13} className="g-id">
        {n.id}
      </text>
    </g>
  );
}

export default function AttackGraph2D() {
  return (
    <figure className="graph2d">
      <svg viewBox="0 0 1000 420" className="graph2d-svg" aria-hidden="true">
        {CONTEXT.map(([a, b, rel]) => (
          <g key={a + b} className="g-edge ctx">
            <path d={edge(a, b)} />
            <text x={(N[a].x + N[b].x) / 2 + (N[a].x === N[b].x ? 10 : 0)} y={(N[a].y + N[b].y) / 2 - 8} className="g-rel" textAnchor={N[a].x === N[b].x ? 'start' : 'middle'}>
              {rel}
            </text>
          </g>
        ))}
        <g className="g-edge missing-edge">
          <path d={edge('tool', 'perm')} />
          <text x={710} y={292} className="g-rel red" textAnchor="start">
            declared approval · historical
          </text>
        </g>
        {PATH.map(([a, b, rel], i) => (
          <g key={a + b} className="g-edge hot" style={{ '--i': i }}>
            <path d={edge(a, b)} pathLength="1" />
            <text x={(N[a].x + N[b].x) / 2} y={N[a].y - 34} className="g-rel">
              {rel}
            </text>
          </g>
        ))}
        {Object.keys(N).map((k) => (
          <Node key={k} k={k} onPath={['finding', 'policy', 'model', 'tool', 'data'].includes(k)} />
        ))}
      </svg>
      <ol className="graph2d-list mono" aria-label="Historical SupportBot illustrative relations, not an authenticated exploit chain">
        <li>finding: prompt-injection</li>
        {PATH.map(([, b, rel]) => (
          <li key={b}>
            <span className="path-rel">{rel}</span> {N[b].kind}: {N[b].id}
          </li>
        ))}
        <li className="red">Historical demo metadata: tool/refund and declared permission/refund-approval</li>
      </ol>
      <figcaption className="fine">
        Historical SupportBot deterministic-stub illustration. Graph relations and permission declarations do not
        prove real model execution, a principal-boundary bypass or a causal exploit chain. No current attack was run.
      </figcaption>
    </figure>
  );
}

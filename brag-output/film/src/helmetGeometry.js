// Copied verbatim from gtm/site-app/src/three/helmetGeometry.js (the site's procedural helmet).
import { IcosahedronGeometry, ExtrudeGeometry, Shape, BufferGeometry, Float32BufferAttribute } from 'three/webgpu';
import { facetize } from './facets.js';

// Procedural faceted Corinthian helmet, echoing the emblem's warrior profile.
// Built from a subdivided icosahedron: vertices are deformed deterministically (so
// shared vertices stay welded) and facets inside the eye/mouth T-slit and the neck
// opening are dropped. +z is the face, +y is up.

const hash = (x, y, z) => {
  const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453;
  return s - Math.floor(s);
};

function deform(x, y, z) {
  const j = (hash(Math.round(x * 1e4), Math.round(y * 1e4), Math.round(z * 1e4)) - 0.5) * 0.035;
  x *= 0.8 + j;
  z *= 1.04 + j;
  y *= 1.06;
  if (y < 0) y *= 1.4;
  // cheek guards close toward the chin, jaw pushes forward
  if (y < -0.25 && z > 0) {
    const t = Math.min(1, (-y - 0.25) / 1.1);
    x *= 1 - 0.34 * t * z;
    z += 0.16 * t * z;
  }
  // neck guard flares at the back
  if (y < -0.3 && z < 0) {
    const t = Math.min(1, (-y - 0.3) / 1.0);
    x *= 1 + 0.1 * t;
    z *= 1 + 0.2 * t;
  }
  // brow ridge over the eye slit
  if (z > 0.45) z += 0.07 * Math.exp(-(((y - 0.34) / 0.1) ** 2));
  return [x, y, z];
}

function removed(cx, cy, cz) {
  if (cy < -0.84) return true; // neck opening
  if (cz < 0.5) return false;
  const ax = Math.abs(cx);
  // eye band either side of the nose guard
  if (cy > 0.02 && cy < 0.24 && ax > 0.1 && ax < 0.6) return true;
  // vertical mouth gap between the cheek guards
  if (cy < -0.3 && ax < 0.12) return true;
  // diagonal from each eye down to the mouth gap
  if (cy <= 0.02 && cy >= -0.3) {
    const mid = 0.12 + (cy + 0.3) * 0.75;
    if (Math.abs(ax - mid) < 0.075) return true;
  }
  return false;
}

function shell() {
  const src = new IcosahedronGeometry(1, 4);
  const p = src.attributes.position.array;
  const out = [];
  for (let i = 0; i < p.length; i += 9) {
    const cx = (p[i] + p[i + 3] + p[i + 6]) / 3;
    const cy = (p[i + 1] + p[i + 4] + p[i + 7]) / 3;
    const cz = (p[i + 2] + p[i + 5] + p[i + 8]) / 3;
    const l = Math.hypot(cx, cy, cz);
    if (removed(cx / l, cy / l, cz / l)) continue;
    for (let k = 0; k < 9; k += 3) out.push(...deform(p[i + k], p[i + k + 1], p[i + k + 2]));
  }
  src.dispose();
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(out, 3));
  return g;
}

function crest() {
  // side profile in (z, y), stored as shape (-z, y) so rotateY(PI/2) maps it back
  const pts = [
    [0.5, 0.96], [0.25, 1.32], [-0.2, 1.46], [-0.7, 1.34], [-1.08, 1.02],
    [-1.18, 0.62], [-0.92, 0.72], [-0.55, 0.96], [-0.1, 1.06], [0.3, 1.02],
  ];
  const s = new Shape();
  pts.forEach(([z, y], i) => (i ? s.lineTo(-z, y) : s.moveTo(-z, y)));
  s.closePath();
  const g = new ExtrudeGeometry(s, {
    depth: 0.1,
    bevelEnabled: true,
    bevelThickness: 0.04,
    bevelSize: 0.03,
    bevelSegments: 1,
  });
  g.rotateY(Math.PI / 2);
  g.translate(-0.05, 0, 0);
  return g;
}

export function createHelmetGeometry() {
  return { shell: facetize(shell(), 11), crest: facetize(crest(), 23) };
}

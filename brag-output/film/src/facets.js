// Copied verbatim from gtm/site-app/src/three/facets.js.
import { BufferAttribute, Vector3 } from 'three/webgpu';

// Deterministic PRNG so the same geometry (and its ignition order) renders every load.
export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Turns any geometry into flat facets and adds the per-facet attributes the facet
// material reads: aBary (seam lines), aFacet (centroid, drives ignition order) and
// aSeed (per-facet jitter so the red wave never looks like a clean gradient).
export function facetize(geometry, seed = 7) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry;
  g.computeVertexNormals();
  const pos = g.attributes.position;
  const count = pos.count;
  const bary = new Float32Array(count * 3);
  const facet = new Float32Array(count * 3);
  const seeds = new Float32Array(count);
  const rand = rng(seed);
  const a = new Vector3();
  const b = new Vector3();
  const c = new Vector3();
  for (let i = 0; i < count; i += 3) {
    a.fromBufferAttribute(pos, i);
    b.fromBufferAttribute(pos, i + 1);
    c.fromBufferAttribute(pos, i + 2);
    const cx = (a.x + b.x + c.x) / 3;
    const cy = (a.y + b.y + c.y) / 3;
    const cz = (a.z + b.z + c.z) / 3;
    const s = rand();
    for (let k = 0; k < 3; k++) {
      const v = i + k;
      bary[v * 3 + k] = 1;
      facet[v * 3] = cx;
      facet[v * 3 + 1] = cy;
      facet[v * 3 + 2] = cz;
      seeds[v] = s;
    }
  }
  g.setAttribute('aBary', new BufferAttribute(bary, 3));
  g.setAttribute('aFacet', new BufferAttribute(facet, 3));
  g.setAttribute('aSeed', new BufferAttribute(seeds, 1));
  return g;
}

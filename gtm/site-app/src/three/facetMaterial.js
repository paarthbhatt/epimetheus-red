import { MeshPhysicalNodeMaterial, DoubleSide, Vector3 } from 'three/webgpu';
import {
  attribute, uniform, float, vec3, color, smoothstep, abs, min, sin, time,
  select, frontFacing, normalView, positionViewDirection, pow, saturate, dot, fwidth,
} from 'three/tsl';

const RED = '#E8232A';

// The brand material: gunmetal facets with hairline seams. `ignite` (0..1) sends one
// red wavefront across the facets from `origin`; facets it has passed keep a red seam
// and the inside of the shell glows, so slits and openings read as "awake".
// A fresnel rim gives the liquid-metal edge without a costly transmission pass.
export function createFacetMaterial({
  origin = [0, 0.1, 1],
  span = 2.6,
  base = '#8f959d',
  metalness = 0.9,
  roughness = 0.3,
  seamSilver = 0.1,
  rim = 0.35,
  doubleSided = true,
} = {}) {
  const uIgnite = uniform(0);
  const uOrigin = uniform(new Vector3(...origin));
  const uSpan = uniform(span);

  const aFacet = attribute('aFacet', 'vec3');
  const aSeed = attribute('aSeed', 'float');
  const aBary = attribute('aBary', 'vec3');
  const red = color(RED);

  const front = aFacet.distance(uOrigin).div(uSpan).add(aSeed.mul(0.14));
  const wave = uIgnite.mul(1.3);
  const lit = smoothstep(front.sub(0.015), front.add(0.015), wave);
  const band = float(1).sub(smoothstep(0.0, 0.12, abs(wave.sub(front)))).mul(select(uIgnite.greaterThan(0.001), float(1), float(0)));

  const edge = min(min(aBary.x, aBary.y), aBary.z);
  const seam = float(1).sub(smoothstep(0.0, fwidth(edge).mul(1.4), edge));

  const pulse = sin(time.mul(1.2).add(aSeed.mul(40))).mul(0.5).add(0.5);
  const fres = pow(float(1).sub(saturate(dot(normalView, positionViewDirection))), 3);

  const outside = vec3(0.72, 0.75, 0.8).mul(fres.mul(rim))
    .add(vec3(0.7).mul(seam.mul(seamSilver).mul(float(1).sub(lit))))
    .add(red.mul(seam.mul(lit).mul(pulse.mul(2.2).add(1.4))))
    .add(red.mul(band.mul(2.4).add(lit.mul(0.05))));
  const inside = red.mul(uIgnite.mul(2.2)).add(vec3(0.01));

  const mat = new MeshPhysicalNodeMaterial({
    metalness,
    roughness,
    clearcoat: 0.55,
    clearcoatRoughness: 0.18,
  });
  if (doubleSided) mat.side = DoubleSide;
  mat.colorNode = select(frontFacing, color(base), color('#040405'));
  mat.metalnessNode = select(frontFacing, float(metalness), float(0));
  mat.roughnessNode = select(frontFacing, float(roughness), float(1));
  mat.emissiveNode = select(frontFacing, outside, inside);

  return { material: mat, uniforms: { ignite: uIgnite, origin: uOrigin, span: uSpan } };
}

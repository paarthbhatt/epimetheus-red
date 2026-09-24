import { MathUtils } from 'three/webgpu';

export const damp = (from, to, lambda, dt) => MathUtils.damp(from, to, lambda, Math.min(dt, 0.1));

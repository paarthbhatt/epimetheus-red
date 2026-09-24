import { useEffect } from 'react';
import * as THREE from 'three/webgpu';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { extend, useThree } from '@react-three/fiber';
import { story } from '../story.js';

// Shared by the Home stage and the sub-page accents: one renderer setup, one
// environment, one pointer feed.
extend(THREE);

// ?webgl forces the WebGL2 backend so the fallback path can be checked on a WebGPU machine.
const params = new URLSearchParams(typeof location !== 'undefined' ? location.search : '');
export const forceWebGL = params.has('webgl');

// <Canvas gl> factory. A lost WebGPU device (driver reset, flaky GPU process) calls
// onLost so the caller can remount on the WebGL2 backend instead of a dead frame.
// Right after a GPU-process reset a fresh WebGL2 context can still come back null,
// so the fallback waits (briefly) until the browser hands one out again.
async function webgl2Ready(tries = 12) {
  for (let i = 0; i < tries; i++) {
    const gl = document.createElement('canvas').getContext('webgl2');
    if (gl) {
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      return;
    }
    await new Promise((r) => setTimeout(r, 250));
  }
}

export function gpuRenderer({ webgl, onLost, antialias = false }) {
  return async (props) => {
    if (webgl) await webgl2Ready();
    const renderer = new THREE.WebGPURenderer({ ...props, antialias, forceWebGL: webgl });
    renderer.onDeviceLost = (info) => {
      console.warn('[stage] WebGPU device lost, switching to WebGL2:', info?.message);
      onLost();
    };
    await renderer.init();
    return renderer;
  };
}

export const backendOf = (gl) => (gl.backend?.isWebGPUBackend ? 'webgpu' : 'webgl2');

// Soft studio reflections for the gunmetal facets. `background` null keeps the
// canvas transparent so an accent sits on the page's own surface.
export function Environment({ background = '#0B0C0E', intensity = 0.55 }) {
  const { gl, scene } = useThree();
  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const room = new RoomEnvironment();
    const rt = pmrem.fromScene(room, 0.04);
    scene.environment = rt.texture;
    scene.environmentIntensity = intensity;
    scene.background = background ? new THREE.Color(background) : null;
    return () => {
      scene.environment = null;
      rt.dispose();
      pmrem.dispose();
      room.traverse((o) => o.geometry?.dispose());
    };
  }, [gl, scene, background, intensity]);
  return null;
}

export function Pointer() {
  useEffect(() => {
    const onMove = (e) => {
      story.pointerX = (e.clientX / window.innerWidth) * 2 - 1;
      story.pointerY = (e.clientY / window.innerHeight) * 2 - 1;
    };
    window.addEventListener('pointermove', onMove, { passive: true });
    return () => window.removeEventListener('pointermove', onMove);
  }, []);
  return null;
}

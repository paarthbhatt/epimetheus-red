import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three/webgpu';
import { pass, float, uniform, vec2 } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { chromaticAberration } from 'three/addons/tsl/display/ChromaticAberrationNode.js';
import { film } from 'three/addons/tsl/display/FilmNode.js';
import { Canvas, useThree, useFrame } from '@react-three/fiber';
import { PerformanceMonitor } from '@react-three/drei/core/PerformanceMonitor.js';
import { Environment, Pointer, backendOf, forceWebGL, gpuRenderer } from './core.jsx';
import Helmet from './Helmet.jsx';
import EngineRing from './EngineRing.jsx';
import AttackGraph from './AttackGraph.jsx';
import { story } from '../story.js';
import { damp } from './damp.js';

// ?poster holds the helmet ignited and centred; scripts/poster.mjs captures it as
// the static poster shown for prefers-reduced-motion and no-WebGL visitors.
const params = new URLSearchParams(typeof location !== 'undefined' ? location.search : '');
const capture = params.has('poster');

// Hero ignition, 0..1, and how hard the red wavefront is "burning" right now
// (peaks mid-ignition, zero once the helmet is fully awake).
const heroIgnite = () => (story.station === 0 ? story.ignite : 1);
const heroFlare = () => (story.station === 0 ? Math.sin(Math.PI * Math.min(1, Math.max(0, story.ignite))) : 0);

function HoldPoster() {
  useFrame(() => {
    story.station = 6;
    story.ignite = 1;
    story.pointerX = 0;
    story.pointerY = 0;
  }, -1);
  return null;
}

// TSL post chain: scene -> restrained bloom -> faint chromatic aberration -> film grain.
function Post({ rich }) {
  const { gl, scene, camera } = useThree();
  const pipeline = useRef(null);
  const bloomRef = useRef(null);
  const flare = useRef(0);
  // Built in an effect (not useMemo) so StrictMode's mount/unmount/mount never
  // renders through a disposed pipeline.
  useEffect(() => {
    const post = new THREE.PostProcessing(gl);
    const scenePass = pass(scene, camera, { samples: rich ? 4 : 0 });
    const color = scenePass.getTextureNode('output');
    const glow = bloom(color, 0.6, 0.3, 0.62);
    bloomRef.current = glow;
    let out = color.add(glow);
    if (rich) out = chromaticAberration(out, uniform(0.18), vec2(0.5, 0.5), uniform(1.01));
    post.outputNode = film(out, float(rich ? 0.1 : 0.06));
    pipeline.current = post;
    return () => {
      pipeline.current = null;
      post.dispose();
    };
  }, [gl, scene, camera, rich]);
  useFrame((_, dt) => {
    // the ignition swells the bloom while the wavefront crosses, then settles
    flare.current = damp(flare.current, heroFlare(), 4, dt);
    if (bloomRef.current) bloomRef.current.strength.value = 0.6 + flare.current * 0.5;
    pipeline.current?.render();
  }, 1);
  return null;
}

function Lights() {
  const red = useRef();
  const v = useRef(0);
  useFrame((_, dt) => {
    v.current = damp(v.current, heroIgnite() + heroFlare() * 0.8, 3, dt);
    red.current.intensity = 2 + v.current * 1.6;
  });
  return (
    <>
      <directionalLight position={[-3, 4, 5]} intensity={1.6} color="#e9ecf0" />
      <directionalLight position={[4, 1, -3]} intensity={2.2} color="#b9c0c9" />
      <pointLight ref={red} position={[0, -2.5, 2]} intensity={2} distance={8} color="#E8232A" />
    </>
  );
}

// Depth: the camera drifts against the pointer and pushes in as the hero ignites,
// so the helmet reads as an object in space rather than a picture.
function CameraRig() {
  const v = useRef({ x: 0, y: 0, z: 7 });
  useFrame((state, dt) => {
    const s = v.current;
    const push = story.station === 0 ? story.ignite : 0;
    s.x = damp(s.x, story.pointerX * 0.22, 1.8, dt);
    s.y = damp(s.y, -story.pointerY * 0.14 + push * 0.06, 1.8, dt);
    s.z = damp(s.z, 7 - push * 0.4, 2.4, dt);
    state.camera.position.set(s.x, s.y, s.z);
    state.camera.lookAt(0, 0, 0);
  });
  return null;
}

export default function Stage({ onBackend, paused = false }) {
  const mobile = typeof window !== 'undefined' && window.matchMedia('(max-width: 760px)').matches;
  const [rich, setRich] = useState(!mobile);
  const [dpr, setDpr] = useState(mobile ? 1.25 : 1.5);
  const [webgl, setWebgl] = useState(forceWebGL);

  return (
    <Canvas
      key={webgl ? 'webgl2' : 'webgpu'}
      className="stage-canvas"
      dpr={dpr}
      camera={{ position: [0, 0, 7], fov: 32, near: 0.1, far: 50 }}
      frameloop={paused ? 'never' : 'always'}
      gl={gpuRenderer({ webgl, onLost: () => setWebgl(true) })}
      onCreated={({ gl }) => onBackend?.(backendOf(gl))}
    >
      <PerformanceMonitor
        onDecline={() => {
          setRich(false);
          setDpr(1);
        }}
      />
      <Environment />
      <Lights />
      {capture ? <HoldPoster /> : (
        <>
          <Pointer />
          <CameraRig />
        </>
      )}
      <Helmet />
      <EngineRing />
      <AttackGraph />
      <Post rich={rich} />
    </Canvas>
  );
}

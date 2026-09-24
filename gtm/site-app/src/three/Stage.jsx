import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three/webgpu';
import { pass, float, uniform, vec2 } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { chromaticAberration } from 'three/addons/tsl/display/ChromaticAberrationNode.js';
import { film } from 'three/addons/tsl/display/FilmNode.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { Canvas, extend, useThree, useFrame } from '@react-three/fiber';
import { PerformanceMonitor } from '@react-three/drei/core/PerformanceMonitor.js';
import Helmet from './Helmet.jsx';
import EngineRing from './EngineRing.jsx';
import AttackGraph from './AttackGraph.jsx';
import { story } from '../story.js';

extend(THREE);

// ?webgl forces the WebGL2 backend so the fallback path can be checked on a WebGPU machine.
const params = new URLSearchParams(typeof location !== 'undefined' ? location.search : '');
const forceWebGL = params.has('webgl');
// ?poster holds the helmet ignited and centred; scripts/poster.mjs captures it as
// the static poster shown for prefers-reduced-motion and no-WebGL visitors.
const capture = params.has('poster');

function HoldPoster() {
  useFrame(() => {
    story.station = 6;
    story.ignite = 1;
    story.pointerX = 0;
    story.pointerY = 0;
  }, -1);
  return null;
}

function Environment() {
  const { gl, scene } = useThree();
  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const room = new RoomEnvironment();
    const rt = pmrem.fromScene(room, 0.04);
    scene.environment = rt.texture;
    scene.environmentIntensity = 0.55;
    scene.background = new THREE.Color('#0B0C0E');
    return () => {
      scene.environment = null;
      rt.dispose();
      pmrem.dispose();
      room.traverse((o) => o.geometry?.dispose());
    };
  }, [gl, scene]);
  return null;
}

// TSL post chain: scene -> restrained bloom -> faint chromatic aberration -> film grain.
function Post({ rich }) {
  const { gl, scene, camera } = useThree();
  const pipeline = useRef(null);
  // Built in an effect (not useMemo) so StrictMode's mount/unmount/mount never
  // renders through a disposed pipeline.
  useEffect(() => {
    const post = new THREE.PostProcessing(gl);
    const scenePass = pass(scene, camera, { samples: rich ? 4 : 0 });
    const color = scenePass.getTextureNode('output');
    let out = color.add(bloom(color, 0.6, 0.3, 0.62));
    if (rich) out = chromaticAberration(out, uniform(0.18), vec2(0.5, 0.5), uniform(1.01));
    post.outputNode = film(out, float(rich ? 0.1 : 0.06));
    pipeline.current = post;
    return () => {
      pipeline.current = null;
      post.dispose();
    };
  }, [gl, scene, camera, rich]);
  useFrame(() => pipeline.current?.render(), 1);
  return null;
}

function Lights() {
  return (
    <>
      <directionalLight position={[-3, 4, 5]} intensity={1.6} color="#e9ecf0" />
      <directionalLight position={[4, 1, -3]} intensity={2.2} color="#b9c0c9" />
      <pointLight position={[0, -2.5, 2]} intensity={2} distance={8} color="#E8232A" />
    </>
  );
}

function Pointer() {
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

export default function Stage({ onBackend }) {
  const mobile = typeof window !== 'undefined' && window.matchMedia('(max-width: 760px)').matches;
  const [rich, setRich] = useState(!mobile);
  const [dpr, setDpr] = useState(mobile ? 1.25 : 1.5);
  // A lost WebGPU device (driver reset, flaky GPU process) remounts the canvas on
  // the WebGL2 backend instead of leaving a dead frame on screen.
  const [webgl, setWebgl] = useState(forceWebGL);

  return (
    <Canvas
      key={webgl ? 'webgl2' : 'webgpu'}
      className="stage-canvas"
      dpr={dpr}
      camera={{ position: [0, 0, 7], fov: 32, near: 0.1, far: 50 }}
      gl={async (props) => {
        const renderer = new THREE.WebGPURenderer({ ...props, antialias: false, forceWebGL: webgl });
        renderer.onDeviceLost = (info) => {
          console.warn('[stage] WebGPU device lost, switching to WebGL2:', info?.message);
          setWebgl(true);
        };
        await renderer.init();
        return renderer;
      }}
      onCreated={({ gl }) => onBackend?.(gl.backend?.isWebGPUBackend ? 'webgpu' : 'webgl2')}
    >
      <PerformanceMonitor
        onDecline={() => {
          setRich(false);
          setDpr(1);
        }}
      />
      <Environment />
      <Lights />
      {capture ? <HoldPoster /> : <Pointer />}
      <Helmet />
      <EngineRing />
      <AttackGraph />
      <Post rich={rich} />
    </Canvas>
  );
}

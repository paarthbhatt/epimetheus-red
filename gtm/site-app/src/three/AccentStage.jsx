import { useState } from 'react';
import { Canvas } from '@react-three/fiber';
import { Environment, Pointer, backendOf, forceWebGL, gpuRenderer } from './core.jsx';
import Shards from './accents/Shards.jsx';
import AttackPath from './accents/AttackPath.jsx';
import HelmetMark from './accents/HelmetMark.jsx';
import Signal from './accents/Signal.jsx';
import Backdrop from './accents/Backdrop.jsx';

// One small transparent canvas per sub-page, lazy-loaded by site/Accent.jsx.
// No post chain: accents are ambient, so they skip bloom and grain entirely.
const SCENES = { shards: Shards, path: AttackPath, helmet: HelmetMark, signal: Signal, backdrop: Backdrop };

function Lights() {
  return (
    <>
      <directionalLight position={[-3, 4, 5]} intensity={1.2} color="#e9ecf0" />
      <directionalLight position={[4, 1, -3]} intensity={1.6} color="#b9c0c9" />
      <pointLight position={[0, -2.5, 2]} intensity={1.4} distance={8} color="#E8232A" />
    </>
  );
}

export default function AccentStage({ scene, active, drive, onBackend }) {
  const Scene = SCENES[scene];
  const mobile = window.matchMedia('(max-width: 760px)').matches;
  const [webgl, setWebgl] = useState(forceWebGL);

  return (
    <Canvas
      key={webgl ? 'webgl2' : 'webgpu'}
      className="accent-canvas"
      dpr={[1, mobile ? 1.25 : 1.5]}
      frameloop={active ? 'always' : 'never'}
      camera={{ position: [0, 0, 7], fov: 32, near: 0.1, far: 50 }}
      gl={gpuRenderer({ webgl, antialias: !mobile, onLost: () => setWebgl(true) })}
      onCreated={({ gl }) => onBackend?.(backendOf(gl))}
    >
      <Environment background={null} intensity={0.45} />
      <Lights />
      <Pointer />
      <Scene drive={drive} />
    </Canvas>
  );
}

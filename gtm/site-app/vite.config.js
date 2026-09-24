import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// Builds straight into gtm/site/ so the static site stays deployable as-is.
// emptyOutDir is off because gtm/site/ also holds sample-report.html and its
// assets/style.css (owned by the report surface). We only own index.html,
// static/ (hashed bundles) and brand/.
const outDir = fileURLToPath(new URL('../site', import.meta.url));

const cleanOwnedOutput = () => ({
  name: 'clean-owned-output',
  apply: 'build',
  buildStart() {
    for (const dir of ['static', 'brand']) {
      rmSync(`${outDir}/${dir}`, { recursive: true, force: true });
    }
  },
});

export default defineConfig({
  base: './',
  plugins: [react(), cleanOwnedOutput()],
  resolve: {
    // Drei and three/addons import 'three'; point them at the WebGPU build so the
    // bundle carries one renderer (WebGPURenderer, which has its own WebGL2 backend).
    alias: [{ find: /^three$/, replacement: 'three/webgpu' }],
  },
  build: {
    outDir,
    emptyOutDir: false,
    assetsDir: 'static',
    target: 'es2022',
    sourcemap: !!process.env.SOURCEMAP,
    minify: !process.env.SOURCEMAP,
    chunkSizeWarningLimit: 1600,
    rollupOptions: {
      onLog(level, log, handler) {
        // R3F references THREE.WebGLRenderer for its default renderer. We always pass a
        // WebGPURenderer factory, so that branch never runs under the three/webgpu alias.
        if (log.code === 'IMPORT_IS_UNDEFINED' && log.message.includes('WebGLRenderer')) return;
        handler(level, log);
      },
    },
  },
});

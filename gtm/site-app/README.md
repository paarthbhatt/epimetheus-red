# Epimetheus Red: flagship site

Source for the marketing site. It builds straight into `gtm/site/`, which stays a
plain static folder you can deploy as-is. `gtm/site/sample-report.html` and
`gtm/site/assets/style.css` belong to the report surface; the build leaves them alone.
It only writes `gtm/site/index.html`, `gtm/site/static/` and `gtm/site/brand/`.

## Run

```sh
cd gtm/site-app
npm install
npm run dev        # http://localhost:5173
npm run build      # writes ../site/index.html, ../site/static/, ../site/brand/
npm run preview    # serves the built ../site/
```

Node 20.19+ or 22.12+ (Vite 8).

## Checks

```sh
npm run verify                 # built site, default backend (WebGPU when available)
npm run verify -- --webgl      # force the WebGL2 backend
npm run verify -- --reduced    # prefers-reduced-motion: static poster, no 3D
npm run verify -- --mobile     # 390x844 touch viewport
```

Each run serves the build, scrolls through every section, saves screenshots to
`.verify/<mode>/`, and exits non-zero on any console error. It needs a local
Chromium (`CHROME_PATH`, default `/usr/bin/chromium`).

`npm run poster` renders `public/brand/poster.webp` from the live hero scene
(`?webgl&poster`). It needs ImageMagick. Run it after changing the helmet, then
build again.

URL flags: `?webgl` forces the WebGL2 backend. `?poster` holds the helmet ignited
and hides the DOM (capture mode).

## Stack

Vite 8, React 19, React Three Fiber 9, Drei (deep imports only), and Three.js
0.180 through `three/webgpu`. `WebGPURenderer` uses WebGPU and falls back to
WebGL2 on its own. GSAP ScrollTrigger drives pins, Lenis handles smooth scroll,
and `motion` handles DOM reveals. Materials and post effects (bloom, restrained
chromatic aberration, film grain) are written in TSL.

## How it degrades

- The 3D bundle is a separate chunk, loaded when the browser is idle. The headline
  paints without it.
- If the WebGPU device is lost at runtime, the canvas remounts on WebGL2.
- If there is no WebGPU and no WebGL2, or the 3D throws, or the visitor prefers
  reduced motion, the page shows the static poster and drops the pins and Lenis.
- On slow frames, drei's `PerformanceMonitor` turns off chromatic aberration and
  MSAA and lowers the DPR to 1.

## Content rules

Every claim on the page lives in `src/content.js`, with its source noted: the moat
one-pager, `gtm/content/demo-teardown.md` (the retest receipt), and the graph
manifest. Do not add numbers, logos or testimonials that aren't in those sources.

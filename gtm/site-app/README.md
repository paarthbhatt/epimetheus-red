# Epimetheus Red: flagship site

Source for the marketing site. It builds straight into `gtm/site/`, which stays a
plain static folder you can deploy as-is. `gtm/site/sample-report.html` and
`gtm/site/assets/style.css` belong to the report surface; the build leaves them alone.
It only writes the page HTML (`index.html`, `platform/`, `how-it-works/`,
`research/`, `assessment/`, `about/`), `static/` and `brand/`.

## Pages

One HTML entry per page (real URLs, crawlable, deployable on any static host).
Each page's `<body>` carries `data-page` and `data-root` so links and public
assets resolve relatively; entries live in `src/entries/`, pages in `src/pages/`.

| URL | Page | Grounded in |
|---|---|---|
| `/` | Home: 3D hero, proof band, lifecycle, problem, engines, fix loop, graph, research, product, standards | moat one-pager, demo teardown, campaign output |
| `/platform/` | The six engines, the finding schema, console / report / Trust Center frames | `platform/app/adapters/*.py`, `platform/app/hunter`, `platform/reports` |
| `/how-it-works/` | Discover, Attack, Verify, Prove, Watch; the fix loop; SVG attack graph | VISION.md, `app/discovery`, `app/retest`, `app/regression`, demo teardown |
| `/research/` | Teardown index and the attack catalog | `ai-red-teaming/attack-catalog.md` |
| `/research/supportbot-teardown/` | The teardown, rendered at build time from `gtm/content/demo-teardown.md` | the doc itself |
| `/assessment/` | Baseline scope, timeline, delivery notes, FAQ | `gtm/03-sales-acquisition.md` |
| `/about/` | Mission, stage, shipped vs roadmap, principles | moat one-pager section 6 |

Only the home page loads GSAP and the 3D chunk. Sub-pages use Lenis, `motion`
reveals, CSS scroll-driven animations and cross-document view transitions.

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
npm run verify -- --page=home  # one page only
```

Each run serves the build, loads every page, scrolls it, saves screenshots to
`.verify/<mode>/`, and exits non-zero on any console error, failed request,
broken internal link, missing or duplicate h1, image without alt, or
horizontal overflow. It needs a local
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

Every claim on the site lives in `src/content.js`, with its source noted: the moat
one-pager, `gtm/content/demo-teardown.md`, the sales doc, the attack catalog, the
engine adapters, `platform/tests`, and the reference-run engagement output. Product
frames (`src/site/Frames.jsx`) are DOM rebuilds of the real console, report and
Trust Center filled with that real output. Do not add numbers, logos or testimonials that aren't in those sources.

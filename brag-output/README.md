# Epimetheus Red launch film

Made with [/brag](https://github.com/latent-spaces/brag) (`/brag-slim` workflow), v2.

- `brag.mp4`: 40.8s, 1920×1080, 30fps, H.264 + AAC, self-made soundtrack. Frame 0 is the poster.
- `brag.jpg`: poster / thumbnail
- `share-copy.txt`: post text, ready to paste
- `brag-plan.md`: angle, storyboard, sound, and where each claim comes from
- `v1/`: the earlier 22s 2D cut

Every line, number and payload on screen is traceable to `gtm/content/demo-teardown.md` and
`gtm/site-app/src/content.js`. Styling follows `gtm/DESIGN-SYSTEM.md`.

## How it's built (`film/`)
- **3D:** three.js `WebGPURenderer` with TSL node materials, the same stack as the marketing site. It
  reuses the site's procedural helmet (`helmetGeometry.js`, `facets.js`, copied verbatim) and the brand
  facet material (`facetMaterial.js`, with the wall-clock `time` node swapped for a `uTime` uniform so
  renders are frame-exact). The engine ring, attack graph, trace tubes and embers follow the site's
  components; the SupportBot modules, hex shield, lock ring and shard bursts are new for the film.
- **Post:** TSL `bloom` → `chromaticAberration` → grain + vignette, ACES filmic tone mapping.
- **Type:** an HTML layer (Chakra Petch, Inter, JetBrains Mono) with labels projected from 3D each frame.
- **Deterministic:** `window.renderFrame(t)` poses everything from `t`; `capture.mjs` serves the folder,
  steps frames in headless Chromium (WebGL2 backend, SwiftShader) and pipes them to ffmpeg.

```bash
cd brag-output/film
npm install                       # three@0.180.0 (the site's version) + playwright
pip install numpy imageio-ffmpeg
FF=$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
python3 audio.py                                   # -> soundtrack.wav
node capture.mjs video "$FF" silent.mp4            # -> silent.mp4 (~20-40 min on CPU)
node capture.mjs stills 35.0                       # -> stills/t35.00.png (poster)
$FF -i silent.mp4 -loop 1 -i stills/t35.00.png -i soundtrack.wav \
  -filter_complex "[1:v]format=yuv420p[p];[0:v][p]overlay=0:0:enable='eq(n,0)':shortest=1[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=7[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t 40.8 ../brag.mp4
```
With a GPU, drop the SwiftShader flags in `capture.mjs` and it renders several times faster.
`capture.mjs` points at `/opt/pw-browsers/chromium-1194`; change `executablePath` for a local install.

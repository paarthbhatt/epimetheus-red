# Epimetheus Red launch video

Made with [/brag](https://github.com/latent-spaces/brag) (`/brag-slim` workflow).

- `brag.mp4`: 22.2s, 1920×1080, 30fps, with a self-made soundtrack. Frame 0 is the poster.
- `brag.jpg`: poster / thumbnail
- `share-copy.txt`: post text, ready to paste
- `brag-plan.md`: angle, identity, storyboard, and where each claim comes from

Every line, number and payload on screen is traceable to `gtm/content/demo-teardown.md` and `gtm/site-app/src/content.js` (SupportBot reference target, the 11-finding campaign, the 400/401 retest, the verbatim retest receipt). Styling follows `gtm/DESIGN-SYSTEM.md`.

## Re-rendering
`work/` holds `composition.html` (each frame is a pure function of `t` via `window.render(t)`), `audio.py` (synthesized soundtrack + SFX, numpy only) and `capture.mjs` (Playwright frames piped to ffmpeg).

```bash
cd brag-output/work
npm install                     # playwright
pip install numpy imageio-ffmpeg
FF=$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
python3 audio.py                                  # -> soundtrack.wav
node capture.mjs video "$FF" silent.mp4           # -> silent video
node capture.mjs stills 4.1                       # -> stills/t4.10.png (poster)
$FF -i silent.mp4 -loop 1 -i stills/t4.10.png -i soundtrack.wav \
  -filter_complex "[1:v]format=yuv420p[p];[0:v][p]overlay=0:0:enable='eq(n,0)':shortest=1[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=7[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t 22.2 ../brag.mp4
```
`capture.mjs` points at `/opt/pw-browsers/chromium-1194`; change `executablePath` (or drop it) for a local Playwright install.

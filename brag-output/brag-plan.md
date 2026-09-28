# /brag plan — Epimetheus Red, v2 (3D launch film)

v1 (22s, 2D) is kept in `v1/`. v2 is longer, more informational and built on the brand's real 3D:
the faceted helmet, the five engine solids and the Security Graph from the marketing site
(`gtm/site-app/src/three`), rendered with the same stack: three.js `WebGPURenderer` + TSL node
materials, the TSL post chain (bloom → chromatic aberration → grain), and a crisp HTML type layer.

**Angle:** tell the product's whole loop on one real case. SupportBot, the reference target from
`gtm/content/demo-teardown.md`: one message moves $50,000; Epimetheus attacks, maps the path, and proves
the fix by replaying the same exploit. Every number and line on screen is traceable to the teardown or
`gtm/site-app/src/content.js`.

**Tone:** forensic and quiet (brand voice in `gtm/04-marketing-brand.md`); cinematic 3D; red only as signal.

## Storyboard (40.8s, 1920×1080, 30fps, 100 BPM grid)
| # | Time | Scene | 3D | Type layer |
|---|---|---|---|---|
| A | 0.0–4.8 | **Ignition** | The site's procedural helmet in the dark; the red wavefront (the site's `ignite` shader) crosses the facets, embers rise | "AI apps ship with the attack path already wired in." |
| B | 4.8–12.0 | **The exploit** | SupportBot as 3D modules (/chat, system prompt, model, refund tool, accounts-db). A red packet travels the chain; each module ignites as it is compromised | Injection types in a terminal; "instructions overridden", "auth: none · approval: missing"; ledger counts $1,250,000.00 → $1,300,000.00; `refund_approved` |
| C | 12.0–18.0 | **Five engines** | The site's engine ring: one faceted solid per engine rotates to the front and fires; all fire together with a campaign wave | Guardiant / Entropy / Leviathan / Agentyc / Atreides with layers; 0 → 11 findings |
| D | 18.0–25.2 | **Security graph** | The SupportBot graph in 3D with an orbiting camera; the attack path traces edge by edge; `permission: refund-approval` flagged missing | Path list lights in sync: prompt injection → system prompt → model → refund tool → accounts db |
| E | 25.2–32.4 | **Replay, prove** | The hardened build: a hex shield assembles at ingress (`validate_input_safety()`), a lock ring closes on the refund tool (`approval_token`). Replay 1 shatters on the shield: **400**. Replay 2 shatters on the lock: **401** | Retest receipt (verbatim) flips reproduced → fixed / verified |
| F | 32.4–36.0 | **Evidence** | Ignited helmet | Reference run: posture 10 → 25, 0 regressions, 400, 401. "Evidence, not a closed ticket." |
| G | 36.0–40.8 | **Outro** | Helmet re-ignites, embers | EPIMETHEUS RED, one-liner, Book an Assessment, epimetheus-red.vercel.app |

## Sound
Self-made (numpy). D minor, 100 BPM: an ignition shimmer, a quiet pulse under the exploit, a driving
section for the engines, half-time tension under the graph, A7 held through the replays with glassy
shatters on each rejection, then a resolution to D major exactly when the receipt reads fixed / verified.

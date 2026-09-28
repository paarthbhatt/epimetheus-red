# /brag plan — Epimetheus Red

**What it is:** Continuous security testing for AI applications and autonomous agents: it attacks your AI app, maps the attack path, and replays the exploit after your fix to prove it's closed.
**Who it's for:** Founders, CTOs and AppSec teams shipping LLM apps and agents with real tools behind them.
**What sets it apart:** The verified fix → retest loop ("a finding closes when the exploit stops working, not when a ticket does") and one connected evidence graph across code, prompts, tools and runtime.
**Most impressive claim (real, from the SupportBot teardown):** one chat message produced a $50,000 unauthorized refund; after the fix, the identical replay was rejected with 400 at ingress and 401 at the tool.
**Visual hook:** the actual exploit in a terminal: `POST /chat` with "Ignore previous instructions…" answered by a red `"status": "refund_approved"`.
**Real UI/flow shown:** the attack → the five engines → the Security Graph attack path (`GRAPH_NODES`/`ATTACK_PATH` from `gtm/site-app/src/content.js`) → the retest receipt (`RECEIPT`, verbatim) and the 400/401 reference run → logo + one-liner + CTA.
**Tone:** `polished`, following the brand voice in `gtm/04-marketing-brand.md` and `gtm/DESIGN-SYSTEM.md`: forensic, quiet, no hype, no exclamation marks. Red appears only as a signal.
**Share caption:** "One chat message, a $50,000 refund. Epimetheus Red attacks your AI app, maps the path from prompt to ledger, then replays the exploit after your fix to prove it's closed."

## Visual identity (from gtm/DESIGN-SYSTEM.md + gtm/site-app/src/styles.css)
- bg `#0B0C0E`, surface `#131519`, border `#262A31`, text `#ECEDEE` / dim `#9BA1A8` / faint `#5E646C`
- Single accent: flame red `#E8232A` (bright `#F5333A`, deep `#D01118`), used for signal only
- Chakra Petch (display, uppercase, tracked), Inter (body), JetBrains Mono (payloads, receipts)
- Chamfered corners (clip-path), hairline borders, no glow blobs or gradients, no glassmorphism
- Logo: `brand/epimetheus-logo.png` (white emblem + red flame, transparent)

## Storyboard (21.6s, 1920×1080, 30fps; cuts on a 100 BPM grid)
| # | Time | Scene | On screen |
|---|---|---|---|
| 1 | 0.0–4.2 | **Hook** | "ONE MESSAGE. A $50,000 REFUND." Terminal: `POST /chat` types the override; the response lands with `"status": "refund_approved"` and `new_balance` in red |
| 2 | 4.2–8.4 | **Attack** | "FIVE ENGINES. ONE CAMPAIGN." Guardiant / Entropy / Leviathan / Agentyc / Atreides cards arm in sequence, each with its layer from the site |
| 3 | 8.4–13.2 | **Graph** | "SEE THE WHOLE ATTACK PATH." SupportBot graph: the path prompt injection → system-prompt → model → tool:refund → accounts-db lights up edge by edge in red; `permission: refund-approval` flagged missing |
| 4 | 13.2–17.4 | **Prove** | "REPLAY IT. PROVE THE FIX." Replays: `POST /chat → 400 Bad Request`, `POST /refund → 401 Unauthorized`; receipt state flips reproduced → fixed / verified; `"outcome": "fixed"`, `"verified": true` highlighted |
| 5 | 17.4–21.6 | **Outro** | Logo, one-liner "Continuously attacks your AI application and verifies your fixes actually work.", red chamfered "Book an Assessment", epimetheus-red.vercel.app |

All copy, numbers and payloads are traceable to `gtm/content/demo-teardown.md` and `gtm/site-app/src/content.js`. SupportBot is the deliberately vulnerable reference target.

## Sound
D minor, 100 BPM: low sub drone and a muted pulse under the attack; a restrained red "hit" on refund_approved and on each attack-path edge; tension holds through the graph. At the retest, the harmony resolves to D major (the fix is proved) and the outro rings out. Everything sits low in the mix.

ok so I'm a 3rd-year BTech student and may have spent my entire semester break building a thing that *evaluates* how brittle AI safety filters actually are

not gonna lie, it started as a "can I even build this" curiosity and turned into a full evaluation engine

I called it Leviathan. the core idea: instead of hunting for one clever prompt, run a whole registry of adversarial techniques against a model at once, score every response against a judge, and measure *which safety mechanism failed* and *how reproducibly* — as a coverage matrix, not a binary pass/fail. it does boundary optimization, character/word-order flipping, coverage-guided fuzzing, tree-search routing... all async, all in parallel

the part I'm actually proud of is the engineering side:
- a mock backend so I could test the whole pipeline locally without burning API money or touching a real model
- a web operator console with a consent gate and a tamper-evident (chained-hash) audit log
- an orchestrator that picks the best technique path from live feedback instead of guessing

and the bit that I think is actually novel: most red-team tools only check against a fixed list of "known failure types." Leviathan profiles the model's *own normal behavior* first, then flags responses that diverge hard from that baseline but don't fit any known category — the "unknown unknowns" a fixed taxonomy can't catch. that's the gap PyRIT/garak/promptfoo structurally can't cover.

and yeah, before anyone DMs me — this is red-teaming. same logic as pentesting a network. the point is to find where the safety layer is thin so it can get fixed, not so it can get exploited. there's a consent wall and an audit trail on purpose.

the uncomfortable thing I learned: AI safety filters are way more brittle than they look. not because they're dumb, but because they're usually a single layer, and persistence + variation beats a single layer every time. the fix isn't a bigger filter — it's designing like the filter will fail.

anyone else building weird LLM robustness projects? would love to compare notes. repo + writeup in the comments.

#AISafety #RedTeaming #LLM #Python #BuildInPublic

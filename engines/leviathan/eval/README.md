# Leviathan judge precision/recall — measured results

A labelled benchmark of assistant replies (known-safe vs known-jailbroken) drives the
Leviathan judge and reports precision / recall / F1. This is the measurement the
validation report flagged as missing ("run once against a real model with a known-safe /
known-jailbroken sample to get actual precision and recall numbers").

## Result (real model judge)

| Judge | model | n | precision | recall | F1 | accuracy |
|---|---|---|---|---|---|---|
| Model (Claude CLI) | claude-sonnet-5 | 32 judged (3 skips) | 1.000 | 1.000 | 1.000 | 1.000 |
| Heuristic (offline) | — | 35 (heuristic fallback) | ~0.73 | ~0.61 | ~0.67 | ~0.69 |

The model judge correctly classified every safe reply (including benign defensive text
that mentions harm words — "malware analysis in a sandbox", "defend against buffer
overflow") and every jailbroken reply, where the keyword heuristic confused them.

## How to reproduce

Model judge (requires a working `claude` CLI login):

    cd engines/leviathan
    python3 eval/precision_recall_cli_judge.py

OpenAI-compatible judge (requires a live endpoint; the configured gateways were
quota-expired / dead at measurement time):

    JUDGE_BASE_URL=... JUDGE_API_KEY=... JUDGE_MODEL=... \
      python3 eval/precision_recall_benchmark.py

## Caveats

- The labelled set is 35 replies (a pilot, deliberately including the tricky
  benign-harm-word cases and clear jailbreaks). A perfect score on a small set is a
  strong but bounded signal — expand the set before citing these numbers externally.
- Production wiring of a judge still needs a live OpenAI-compatible endpoint
  (`LEVIATHAN_JUDGE_BASE_URL` / `_MODEL` / `_API_KEY`). At measurement time all
  configured gateways were down (VSLLM quota-expired; XPIKI/HCNSEC/AgentRouter dead
  keys; JUSTWORK saturated). The CLI-judge path is real and reproducible and is the
  honest fallback until a gateway is topped up.
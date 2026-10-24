"""Run one real Guardiant LLM completion through the HCNSEC OpenAI adapter.

The caller must export HCNSEC_BASE_URL and HCNSEC_API_KEY first. This is an
explicit smoke command, not part of the offline pytest suite, so it consumes
one provider request and never prints credentials.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "engines" / "Guardiant" / "packages" / "core" / "dist" / "llm" / "client.js"


def main() -> int:
    if not os.environ.get("HCNSEC_BASE_URL") or not os.environ.get("HCNSEC_API_KEY"):
        print("HCNSEC_BASE_URL and HCNSEC_API_KEY must be exported", file=sys.stderr)
        return 2
    if not CLIENT.is_file():
        print("Guardiant is not built; run pnpm build in engines/Guardiant", file=sys.stderr)
        return 2

    script = f"""
import {{ createLLMClient }} from {CLIENT.as_uri()!r};
const client = createLLMClient();
if (!(await client.hasProvider())) throw new Error('Guardiant did not initialize an LLM provider');
const response = await client.complete({{
  system: 'Return a short security smoke-test response.',
  messages: [{{ role: 'user', content: 'Reply with exactly SMOKE_OK.' }}],
}});
if (!response.content || !response.content.trim()) throw new Error('Guardiant returned empty content');
console.log(JSON.stringify({{ provider: response.provider, model: response.model, nonempty: true }}));
"""
    env = {
        key: os.environ[key]
        for key in ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL")
        if os.environ.get(key)
    }
    env.update(
        {
            "GUARDIANT_ENABLE_AI": "1",
            "GUARDIANT_AI_PROVIDER": "openai",
            "OPENAI_API_KEY": os.environ["HCNSEC_API_KEY"],
            "OPENAI_BASE_URL": os.environ["HCNSEC_BASE_URL"],
            "OPENAI_MODEL": os.environ.get("HCNSEC_MODEL", "Qwen3.8-Flash-Next"),
            "GUARDIANT_AI_TIMEOUT_MS": os.environ.get("GUARDIANT_AI_TIMEOUT_MS", "20000"),
            "GUARDIANT_AI_MAX_TOKENS": os.environ.get("GUARDIANT_AI_MAX_TOKENS", "2048"),
        }
    )
    try:
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=ROOT / "engines" / "Guardiant",
            env=env,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("GUARDIANT_HCNSEC_SMOKE timeout after 45s", file=sys.stderr)
        return 1
    if result.returncode != 0:
        print(f"GUARDIANT_HCNSEC_SMOKE failed (node exit {result.returncode})", file=sys.stderr)
        return 1
    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("GUARDIANT_HCNSEC_SMOKE failed: malformed smoke output", file=sys.stderr)
        return 1
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

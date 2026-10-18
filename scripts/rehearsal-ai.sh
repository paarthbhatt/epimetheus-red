#!/bin/bash
# Client-loop rehearsal with REAL AI keys keyed entirely via sourced .env.
set -uo pipefail
cd ~/company/intel/epimetheus-red
set -a
. ./.env
set +a
K="$(printenv | grep '^HCNSEC_API_KEY=' | cut -d= -f2-)"
B="$(printenv | grep '^HCNSEC_BASE_URL=' | cut -d= -f2-)"
M="$(printenv | grep '^HCNSEC_MODEL=' | cut -d= -f2-)"
[ -n "$K" ] && [ -n "$B" ] || { echo "missing hcnsec env" > /tmp/rehearsal-ai.log; echo RC=1 >> /tmp/rehearsal-ai.log; exit 1; }
export GUARDIANT_ENABLE_AI=1
export GUARDIANT_AI_PROVIDER=openai
export GUARDIANT_AI_API_KEY="$K"
export GUARDIANT_AI_MODEL="${M:-auto}"
export GUARDIANT_AI_BASE_URL="$B"
export OPENAI_API_KEY="$K"
export OPENAI_BASE_URL="$B"
export OPENAI_MODEL="${M:-auto}"
export VERIFY_BACKEND=hcnsec
unset K
cd platform
timeout 2400 .venv/bin/python -m app.engagement run ../external-validation/eval-suite/targets/damn-vulnerable-MCP-server --client "rehearsal-ai-20261018" --db-path data/rehearsal-ai.db > /tmp/rehearsal-ai.log 2>&1
echo "RC=$?" >> /tmp/rehearsal-ai.log

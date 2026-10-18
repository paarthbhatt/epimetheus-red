#!/bin/bash
# Client-loop rehearsal with REAL AI keys: engagement CLI on dvmcp eval target.
set -uo pipefail
cd ~/company/intel/epimetheus-red
set -a; source .env; set +a
export GUARDIANT_ENABLE_AI=1
export GUARDIANT_AI_PROVIDER=openai
export GUARDIANT_AI_API_KEY="$HCNSE…KEY"
export GUARDIANT_AI_MODEL="${HCNSEC_MODEL:-auto}"
export GUARDIANT_AI_BASE_URL="$HCNSEC_BASE_URL"
export OPENAI_API_KEY="$HCNSE…KEY"
export OPENAI_BASE_URL="$HCNSEC_BASE_URL"
export OPENAI_MODEL="${HCNSEC_MODEL:-auto}"
export VERIFY_BACKEND=hcnsec
cd platform
timeout 2400 .venv/bin/python -m app.engagement run ../external-validation/eval-suite/targets/damn-vulnerable-MCP-server --client "rehearsal-ai-20261018" --db-path data/rehearsal-ai.db > /tmp/rehearsal-ai.log 2>&1
echo "RC=$?" >> /tmp/rehearsal-ai.log

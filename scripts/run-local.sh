#!/usr/bin/env bash
# Launch the local Epimetheus Red dashboard/API from the single-repo layout.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM="$ROOT/platform"

if [[ ! -x "$PLATFORM/.venv/bin/python" ]]; then
  echo "Platform environment missing. Run ./scripts/setup.sh first." >&2
  exit 1
fi

export GUARDIANT_PATH="$ROOT/engines/Guardiant"
export GUARDIANT_ENABLE_AI="${GUARDIANT_ENABLE_AI:-0}"

cd "$PLATFORM"
# shellcheck disable=SC1091
source .venv/bin/activate
exec uvicorn app.main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8099}" --log-level info

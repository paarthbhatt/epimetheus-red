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
export GUARDIANT_ENABLE_AI="${GUARDIANT_ENABLE_AI:-1}"

# Refuse to expose the control plane on a non-loopback interface unless a
# write token is configured. The five mutating API routes fall back to
# loopback-only access when EPIM_API_TOKEN is unset (see app/security/auth.py),
# so a 0.0.0.0 bind without a token would publish an unauthenticated,
# scan-triggering, state-mutating API to the network (BATCAVE-126).
HOST="${HOST:-127.0.0.1}"
case "$HOST" in
  127.0.0.1|::1|localhost) ;;
  *)
    if [[ -z "${EPIM_API_TOKEN:-}" ]]; then
      echo "Refusing to start: HOST=$HOST is not loopback and EPIM_API_TOKEN is unset." >&2
      echo "A non-loopback bind without a token would expose the unauthenticated," >&2
      echo "state-mutating control plane to the network. Set EPIM_API_TOKEN (via" >&2
      echo "~/.hermes/.env or the environment) before binding to $HOST, or keep HOST" >&2
      echo "on 127.0.0.1 for local development." >&2
      exit 1
    fi
    ;;
esac

cd "$PLATFORM"
# shellcheck disable=SC1091
source .venv/bin/activate
exec uvicorn app.main:app --host "$HOST" --port "${PORT:-8099}" --log-level info

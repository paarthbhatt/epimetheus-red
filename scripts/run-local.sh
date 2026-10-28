#!/usr/bin/env bash
# Launch the local Epimetheus Red dashboard/API from the single-repo layout.
#
# Security defaults (do not weaken them casually):
#   * Every data endpoint requires the operator key below. There is no
#     unauthenticated read mode.
#   * The key is generated once into platform/data/.api_key (chmod 600) and
#     reused; the server refuses to serve security data without it.
#   * The server binds to 127.0.0.1 unless HOST is explicitly overridden.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM="$ROOT/platform"

if [[ ! -x "$PLATFORM/.venv/bin/python" ]]; then
  echo "Platform environment missing. Run ./scripts/setup.sh first." >&2
  exit 1
fi

# Local secrets/config (gitignored): HCNSEC_* verification backend, scopes, etc.
if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

# Operator key: generated on first run, reused after that.
KEY_FILE="$PLATFORM/data/.api_key"
if [[ -z "${ER_API_KEY:-}" ]]; then
  mkdir -p "$(dirname "$KEY_FILE")"
  if [[ ! -s "$KEY_FILE" ]]; then
    ( umask 077; python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$KEY_FILE" )
  fi
  chmod 600 "$KEY_FILE"
  ER_API_KEY="$(cat "$KEY_FILE")"
fi
export ER_API_KEY

export GUARDIANT_PATH="$ROOT/engines/Guardiant"
export GUARDIANT_ENABLE_AI="${GUARDIANT_ENABLE_AI:-0}"

cd "$PLATFORM"
# shellcheck disable=SC1091
source .venv/bin/activate
echo "Epimetheus Red console: http://${HOST:-127.0.0.1}:${PORT:-8099}/"
echo "Operator API key: $ER_API_KEY"
echo "  (stored in $KEY_FILE; enter it in the console's unlock prompt)"
exec uvicorn app.main:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8099}" --log-level info

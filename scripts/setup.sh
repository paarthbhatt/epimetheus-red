#!/usr/bin/env bash
# Set up Epimetheus Red from one clone, including its engine submodules.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM="$ROOT/platform"

command -v python3 >/dev/null || { echo "Python 3 is required." >&2; exit 1; }
command -v node >/dev/null || { echo "Node.js 20+ is required for Guardiant." >&2; exit 1; }
command -v pnpm >/dev/null || { echo "pnpm 9+ is required for Guardiant." >&2; exit 1; }

NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
if (( NODE_MAJOR < 20 )); then
  echo "Node.js 20+ is required (found $(node -v)). Run: mise install" >&2
  exit 1
fi

cd "$ROOT"
git submodule update --init --recursive

cd "$PLATFORM"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install -e '.[dev]'

# Build Guardiant in dependency order. Avoids a full turbo build, which can
# consume excessive memory by building the dashboard app alongside the CLI.
cd "$ROOT/engines/Guardiant"
# Vendored source intentionally excludes generated outputs. Clear stale TS build
# cache in case a user previously built with a different Node/compiler version.
find packages apps -name '*.tsbuildinfo' -delete
pnpm install --frozen-lockfile
for pkg in shared queue database core; do
  pnpm --filter "@guardiant/$pkg" build
done
pnpm --filter @guardiant/cli build

# Verify the REAL CLI built and runs. If it did not, fail loudly — the platform
# must never silently fall back to the lightweight static scanner and keep
# calling the result "Guardiant" (issue BATCAVE-89 fix #1).
CLI_ENTRY="$ROOT/engines/Guardiant/apps/cli/dist/index.js"
if [[ ! -f "$CLI_ENTRY" ]]; then
  echo "FATAL: Guardiant CLI build produced no $CLI_ENTRY — refusing to continue." >&2
  exit 1
fi
if ! node "$CLI_ENTRY" --version >/dev/null 2>&1; then
  echo "FATAL: Guardiant CLI built but does not run ($CLI_ENTRY --version failed)." >&2
  exit 1
fi
echo "Guardiant CLI verified: $(node "$CLI_ENTRY" --version)"

echo
echo "Setup complete. Configure local engine provider credentials in:"
echo "  $ROOT/engines/Guardiant/.env"
echo "Then run: ./scripts/run-local.sh"

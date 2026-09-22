#!/usr/bin/env bash
# Set up Epimetheus Red from one clone. No engine submodule/init step required.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM="$ROOT/platform"

command -v python3 >/dev/null || { echo "Python 3 is required." >&2; exit 1; }
command -v node >/dev/null || { echo "Node.js 22 LTS is required for Guardiant." >&2; exit 1; }
command -v pnpm >/dev/null || { echo "pnpm 9+ is required for Guardiant." >&2; exit 1; }

NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
if [[ "$NODE_MAJOR" != "22" ]]; then
  echo "Node 22 LTS is required (found $(node -v)). Run: mise install" >&2
  exit 1
fi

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

echo
echo "Setup complete. Configure local engine provider credentials in:"
echo "  $ROOT/engines/Guardiant/.env"
echo "Then run: ./scripts/run-local.sh"

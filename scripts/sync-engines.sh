#!/usr/bin/env bash
# sync-engines.sh — refresh umbrella submodule pointers to each engine's latest main.
#
# The five engines live as git submodules under engines/. After an engine repo
# gets new commits on main (PR merged), run this to bump the umbrella's pinned
# pointer(s) and commit the bump. Single source of truth stays the engine repos;
# the umbrella only tracks which commit of each it references.
#
# Usage:
#   ./scripts/sync-engines.sh                 # sync all five engines
#   ./scripts/sync-engines.sh Guardiant       # sync only named engine(s)
#   ./scripts/sync-engines.sh --no-push       # commit the bump but don't push
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ENGINES=(Atreides entropy-firewall Agentyc Guardiant leviathan)
PUSH=1
SELECTED=()

for arg in "$@"; do
  case "$arg" in
    --no-push) PUSH=0 ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) SELECTED+=("$arg") ;;
  esac
done
[ ${#SELECTED[@]} -gt 0 ] && ENGINES=("${SELECTED[@]}")

if [ ! -f .gitmodules ]; then
  echo "error: no .gitmodules — run from the epimetheus-red umbrella root." >&2
  exit 1
fi

BUMPED=()
for e in "${ENGINES[@]}"; do
  path="engines/$e"
  if [ ! -e "$path/.git" ] && ! git submodule status "$path" >/dev/null 2>&1; then
    echo "skip $e: not a submodule" >&2
    continue
  fi
  before="$(git -C "$path" rev-parse --short HEAD 2>/dev/null || echo none)"
  git -C "$path" fetch -q origin main
  git -C "$path" checkout -q main
  git -C "$path" reset --hard -q origin/main
  after="$(git -C "$path" rev-parse --short HEAD)"
  if [ "$before" != "$after" ]; then
    git add "$path"
    BUMPED+=("$e $before -> $after")
    echo "bumped $e: $before -> $after"
  else
    echo "unchanged $e: $after"
  fi
done

if [ ${#BUMPED[@]} -eq 0 ]; then
  echo "nothing to bump; umbrella already current."
  exit 0
fi

msg="chore(engines): sync submodule pointers to latest main"$'\n\n'
for b in "${BUMPED[@]}"; do msg+="- $b"$'\n'; done
git -c user.name="Parth Bhatt" -c user.email="paarthbhatt37@gmail.com" commit -q -m "$msg"
echo "committed umbrella pointer bump."

if [ "$PUSH" -eq 1 ]; then
  branch="$(git rev-parse --abbrev-ref HEAD)"
  git push -q origin "$branch"
  echo "pushed to origin/$branch."
else
  echo "--no-push: left the commit local."
fi

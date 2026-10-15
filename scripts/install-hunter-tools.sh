#!/usr/bin/env bash
# Install the pinned Linux/amd64 Hunter command-line tools.
#
# This script is intentionally self-contained: it verifies every downloaded
# release artifact before installing it and fails if any installed command
# cannot report its version.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="$ROOT/platform/bin"
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/hunter-tools.XXXXXX")"

cleanup() {
  rm -rf -- "$TMP_DIR"
}
trap cleanup EXIT

readonly NUCLEI_VERSION="3.11.1"
readonly NUCLEI_URL="https://github.com/projectdiscovery/nuclei/releases/download/v${NUCLEI_VERSION}/nuclei_${NUCLEI_VERSION}_linux_amd64.zip"
readonly NUCLEI_SHA256="ea63d4ae232808cd7c6bc00d0142428e231fab59dae01042246097d195835ab6"

readonly SUBFINDER_VERSION="2.17.0"
readonly SUBFINDER_URL="https://github.com/projectdiscovery/subfinder/releases/download/v${SUBFINDER_VERSION}/subfinder_${SUBFINDER_VERSION}_linux_amd64.zip"
readonly SUBFINDER_SHA256="a39c3e5c7a26ef3c430915c4d6cbf7716a00f26769a75e9405aba796142eba37"

readonly KATANA_VERSION="1.8.0"
readonly KATANA_URL="https://github.com/projectdiscovery/katana/releases/download/v${KATANA_VERSION}/katana_${KATANA_VERSION}_linux_amd64.zip"
readonly KATANA_SHA256="cb027ae99d0757061b70c07a15c7a80f62c5a535ab52c4a329f80c4b0a7309d2"

readonly DALFOX_VERSION="3.2.4"
readonly DALFOX_URL="https://github.com/hahwul/dalfox/releases/download/v${DALFOX_VERSION}/dalfox-v${DALFOX_VERSION}-linux-x86_64.tar.gz"
readonly DALFOX_SHA256="aaef3f3d26d2de6d4e61ef5295151d9de36e111981618136ac7ec54b578582b8"

readonly GOBUSTER_VERSION="3.8.2"
readonly GOBUSTER_URL="https://github.com/OJ/gobuster/releases/download/v${GOBUSTER_VERSION}/gobuster_Linux_x86_64.tar.gz"
readonly GOBUSTER_SHA256="c8a8c6a966eeb011d682a0ef2305a3e3a86b8b3fabe744350c00a766cc0f8021"

readonly WAFW00F_VERSION="2.4.2"
readonly WAFW00F_URL="https://files.pythonhosted.org/packages/aa/7d/bfa88180b9a1163d467ec11e0c9c2d7eb09ad47be048009360fae34f22fc/wafw00f-${WAFW00F_VERSION}-py3-none-any.whl"
readonly WAFW00F_SHA256="c9a3df6e49b3ca913bd3a1a52dc7112ae0bc08c2bc0cfc0fd90e5982a202c05a"

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    printf 'ERROR: required command not found: %s\n' "$1" >&2
    exit 1
  fi
}

require_command curl
require_command install
require_command sha256sum
require_command tar
require_command unzip
require_command python3

if [[ "$(uname -s)" != "Linux" || "$(uname -m)" != "x86_64" ]]; then
  printf 'ERROR: this installer only supports Linux/amd64 (found %s/%s)\n' "$(uname -s)" "$(uname -m)" >&2
  exit 1
fi

mkdir -p -- "$BIN_DIR"

download_verified() {
  local url="$1"
  local expected_sha256="$2"
  local destination="$3"
  local actual_sha256

  curl --fail --silent --show-error --location --retry 3 --retry-delay 1 \
    --output "$destination" "$url"
  read -r actual_sha256 _ < <(sha256sum "$destination")
  if [[ "$actual_sha256" != "$expected_sha256" ]]; then
    printf 'ERROR: SHA-256 mismatch for %s (expected %s, got %s)\n' \
      "$url" "$expected_sha256" "$actual_sha256" >&2
    exit 1
  fi
}

install_archive_tool() {
  local binary="$1"
  local url="$2"
  local expected_sha256="$3"
  local format="$4"
  local archive="$TMP_DIR/${binary}.${format}"
  local stage="$TMP_DIR/${binary}-stage"
  local candidate=""
  local possible

  printf 'Downloading %s...\n' "$binary"
  download_verified "$url" "$expected_sha256" "$archive"
  mkdir -p -- "$stage"
  if [[ "$format" == "zip" ]]; then
    unzip -q "$archive" -d "$stage"
  else
    tar -xzf "$archive" -C "$stage"
  fi

  for possible in "$stage/$binary" "$stage"/*/"$binary"; do
    if [[ -f "$possible" ]]; then
      candidate="$possible"
      break
    fi
  done
  if [[ -z "$candidate" ]]; then
    printf 'ERROR: %s was not present in %s\n' "$binary" "$url" >&2
    exit 1
  fi

  install -m 0755 "$candidate" "$BIN_DIR/.${binary}.new"
  mv -f -- "$BIN_DIR/.${binary}.new" "$BIN_DIR/$binary"
}

install_wafw00f() {
  local wheel="$TMP_DIR/wafw00f-${WAFW00F_VERSION}-py3-none-any.whl"
  local stage="$TMP_DIR/wafw00f-venv"
  local target="$BIN_DIR/.wafw00f-venv"
  local wrapper_tmp="$BIN_DIR/.wafw00f.new"

  printf 'Installing wafw00f %s from PyPI wheel...\n' "$WAFW00F_VERSION"
  download_verified "$WAFW00F_URL" "$WAFW00F_SHA256" "$wheel"
  python3 -m venv "$stage"
  "$stage/bin/python" -m pip install --disable-pip-version-check --no-cache-dir \
    --upgrade "$wheel"

  rm -rf -- "$target"
  mv -- "$stage" "$target"
  cat >"$wrapper_tmp" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "$SCRIPT_DIR/.wafw00f-venv/bin/python" -c \
  'from wafw00f.main import main; main()' "$@"
EOF
  install -m 0755 "$wrapper_tmp" "$BIN_DIR/wafw00f"
  rm -f -- "$wrapper_tmp"
}

verify_tool() {
  local binary="$1"
  shift
  local output

  if [[ ! -x "$BIN_DIR/$binary" ]]; then
    printf 'ERROR: expected executable is missing: %s\n' "$BIN_DIR/$binary" >&2
    exit 1
  fi
  if ! output=$("$BIN_DIR/$binary" "$@" 2>&1); then
    printf 'ERROR: %s %s failed:\n%s\n' "$binary" "$*" "$output" >&2
    exit 1
  fi
  printf 'VERIFIED %s %s\n%s\n' "$binary" "$*" "$output"
}

install_archive_tool nuclei "$NUCLEI_URL" "$NUCLEI_SHA256" zip
install_archive_tool subfinder "$SUBFINDER_URL" "$SUBFINDER_SHA256" zip
install_archive_tool katana "$KATANA_URL" "$KATANA_SHA256" zip
install_archive_tool dalfox "$DALFOX_URL" "$DALFOX_SHA256" tar.gz
install_archive_tool gobuster "$GOBUSTER_URL" "$GOBUSTER_SHA256" tar.gz
install_wafw00f

verify_tool nuclei -version
verify_tool subfinder -version
verify_tool katana -version
verify_tool dalfox --version
verify_tool gobuster --version
verify_tool wafw00f --version

printf 'Hunter arsenal installed and verified in %s\n' "$BIN_DIR"

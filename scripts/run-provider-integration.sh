#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${HCNSEC_BASE_URL:?HCNSEC_BASE_URL is required}"
: "${HCNSEC_API_KEY:?HCNSEC_API_KEY is required}"
: "${HCNSEC_MODEL:?HCNSEC_MODEL is required}"

provider_host="$({ python3 - "$HCNSEC_BASE_URL" <<'PY'
import sys
from urllib.parse import urlsplit
parts = urlsplit(sys.argv[1])
if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
    raise SystemExit("HCNSEC_BASE_URL must be a credential-free HTTPS URL")
print(parts.hostname)
PY
} )"

mapfile -t provider_ips < <(python3 - "$provider_host" <<'PY'
import socket, sys
for value in sorted({item[4][0] for item in socket.getaddrinfo(sys.argv[1], 443)}):
    print(value)
PY
)
if [[ ${#provider_ips[@]} -eq 0 ]]; then
  echo "provider host did not resolve" >&2
  exit 1
fi

v4_backup="$(mktemp)"
v6_backup="$(mktemp)"
policy="$(mktemp)"
sudo iptables-save >"$v4_backup"
sudo ip6tables-save >"$v6_backup"
restore_firewall() {
  sudo iptables-restore <"$v4_backup"
  sudo ip6tables-restore <"$v6_backup"
  rm -f "$v4_backup" "$v6_backup" "$policy"
}
trap restore_firewall EXIT

sudo iptables -F OUTPUT
sudo iptables -P OUTPUT DROP
sudo iptables -A OUTPUT -o lo -j ACCEPT
sudo iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
sudo iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

sudo ip6tables -F OUTPUT
sudo ip6tables -P OUTPUT DROP
sudo ip6tables -A OUTPUT -o lo -j ACCEPT
sudo ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
sudo ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

for ip in "${provider_ips[@]}"; do
  if [[ "$ip" == *:* ]]; then
    sudo ip6tables -A OUTPUT -p tcp -d "$ip" --dport 443 -j ACCEPT
  else
    sudo iptables -A OUTPUT -p tcp -d "$ip" --dport 443 -j ACCEPT
  fi
done

ruleset_id="sha256:$(sudo iptables-save | sha256sum | cut -d' ' -f1)"
python3 "$ROOT/scripts/create-approved-egress-policy.py" \
  --sandbox-id "github-runner-${GITHUB_RUN_ID:-manual}" \
  --approved-by "provider-integration-workflow" \
  --network-control external_firewall \
  --network-control-id "$ruleset_id" \
  --target-host 127.0.0.1 \
  --provider-host "$provider_host" \
  --hours 1 \
  --output "$policy"

export ER_RUN_PROVIDER_INTEGRATION=1
export ER_EXECUTION_MODE=approved_egress
export ER_APPROVED_EGRESS_POLICY="$policy"
export GUARDIANT_ENABLE_AI=1
export GUARDIANT_AI_PROVIDER=openai
export GUARDIANT_AI_BASE_URL="$HCNSEC_BASE_URL"
export GUARDIANT_AI_API_KEY="$HCNSEC_API_KEY"
export GUARDIANT_AI_MODEL="$HCNSEC_MODEL"

cd "$ROOT/platform"
.venv/bin/python -m pytest -q -m provider_integration \
  tests/test_provider_publishable_integration.py

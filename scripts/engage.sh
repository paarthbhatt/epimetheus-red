#!/usr/bin/env bash
# Thin per-client engagement launcher (BRIEF-E2E / gtm/08 Phase A).
#   Usage: engage.sh <repo_path> <tenant_name> [--confirm-scope]
# Scope gate -> per-tenant ER_DB_PATH -> tenancy registry row -> campaign via the
# existing `python -m app.engagement` CLI -> prints report path, degraded_reasons,
# tools_run. YAGNI: no server, no deps, no rebuild of the orchestrator.
#
# This is the customer-delivery path, not an AI-off diagnostic shortcut. It
# requires authorization evidence, approved egress, real Guardiant AI and HCNSEC.
set -euo pipefail

usage() {
  echo "usage: $(basename "$0") <repo_path> <tenant_name> [--confirm-scope]" >&2
  echo "  allowlist: \$ER_SCOPE_ALLOWLIST (colon-separated dirs)," >&2
  echo "  default: <repo>/external-validation/eval-suite/targets" >&2
  exit 2
}

CONFIRM_SCOPE=0
ARGS=()
for a in "$@"; do
  case "$a" in
    --confirm-scope) CONFIRM_SCOPE=1 ;;
    -h|--help) usage ;;
    *) ARGS+=("$a") ;;
  esac
done
[[ ${#ARGS[@]} -eq 2 ]] || usage
REPO="${ARGS[0]}"
TENANT="${ARGS[1]}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM="$ROOT/platform"
PY="$PLATFORM/.venv/bin/python"
[[ -x "$PY" ]] || { echo "Platform env missing. Run ./scripts/setup.sh first." >&2; exit 1; }
[[ -d "$REPO" ]] || { echo "repo path not found: $REPO" >&2; exit 1; }
REPO="$(cd "$REPO" && pwd -P)"

# --- Scope gate (scope-honesty per methodology) -----------------------------
ALLOWLIST="${ER_SCOPE_ALLOWLIST:-$ROOT/external-validation/eval-suite/targets}"
IN_SCOPE=0
IFS=':' read -ra DIRS <<< "$ALLOWLIST"
for d in "${DIRS[@]}"; do
  [[ -d "$d" ]] || continue
  case "$REPO/" in "$(cd "$d" && pwd -P)/"*) IN_SCOPE=1 ;; esac
done
if [[ $IN_SCOPE -eq 0 && $CONFIRM_SCOPE -eq 0 ]]; then
  echo "REFUSED: $REPO is outside the scope allowlist ($ALLOWLIST)." >&2
  echo "Pass --confirm-scope to override (written RoE required for real clients)." >&2
  exit 1
fi
SCOPE_NOTE=$([[ $IN_SCOPE -eq 1 ]] && echo "allowlisted" || echo "OVERRIDE --confirm-scope")

# --- Per-tenant identity + storage ------------------------------------------
SLUG="$(printf '%s' "$TENANT" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//')"
[[ -n "$SLUG" ]] || { echo "tenant name produced empty slug" >&2; exit 1; }
DATE="$(date +%F)"
export ER_DB_PATH="${ER_DB_PATH:-$PLATFORM/data/$SLUG.db}"
OUT_DIR="$ROOT/reports/$SLUG-$DATE"
mkdir -p "$OUT_DIR" "$(dirname "$ER_DB_PATH")"

# --- Customer-delivery prerequisites ----------------------------------------
required=(
  ER_APPROVED_EGRESS_POLICY HCNSEC_BASE_URL HCNSEC_API_KEY
  GUARDIANT_AI_PROVIDER GUARDIANT_AI_API_KEY GUARDIANT_AI_MODEL GUARDIANT_AI_BASE_URL
  ER_ROE_EVIDENCE ER_SCOPE_EVIDENCE ER_OUT_OF_SCOPE_EVIDENCE
  ER_DATA_HANDLING_EVIDENCE ER_CONTACT_EVIDENCE ER_EMERGENCY_STOP_EVIDENCE
)
for name in "${required[@]}"; do
  [[ -n "${!name:-}" ]] || {
    echo "REFUSED: $name is required for a customer engagement." >&2
    exit 1
  }
done
[[ "${ER_EXECUTION_MODE:-}" == "approved_egress" ]] || {
  echo "REFUSED: ER_EXECUTION_MODE must be approved_egress." >&2
  exit 1
}
[[ "${GUARDIANT_ENABLE_AI:-}" == "1" ]] || {
  echo "REFUSED: GUARDIANT_ENABLE_AI=1 is required; static fallback cannot publish." >&2
  exit 1
}

echo "== Epimetheus Red engagement intake =="
echo "  tenant        $TENANT (slug: $SLUG)"
echo "  target        $REPO"
echo "  scope         $SCOPE_NOTE"
echo "  db (per-tenant) $ER_DB_PATH"
echo "  report dir    $OUT_DIR"
echo "  execution     approved_egress (policy: $ER_APPROVED_EGRESS_POLICY)"
echo "  verification  real Guardiant AI + HCNSEC required; any failure blocks output"

cd "$PLATFORM"

# Registry row (tenancy.py), idempotent — checklist item "Registry row created".
"$PY" - "$SLUG" "$TENANT" "$REPO" "$ER_DB_PATH" <<'PYEOF'
import sys
from app.tenancy import Tenant, create_tenant, get_tenant
tid, name, repo, db = sys.argv[1:5]
if not get_tenant(tid, path=db):
    create_tenant(Tenant.new(tenant_id=tid, name=name, repo_path=repo), path=db)
    print(f"  registry        tenant row created: {tid}")
else:
    print(f"  registry        tenant row exists:  {tid}")
PYEOF

# --- Run the engagement loop (discover -> campaign -> report -> receipts) ---
"$PY" -m app.engagement run "$REPO" --client "$TENANT" \
  --output-dir "$OUT_DIR" --db-path "$ER_DB_PATH" \
  --auth-evidence "signed_roe=$ER_ROE_EVIDENCE" \
  --auth-evidence "scope_defined=$ER_SCOPE_EVIDENCE" \
  --auth-evidence "out_of_scope_ack=$ER_OUT_OF_SCOPE_EVIDENCE" \
  --auth-evidence "data_handling=$ER_DATA_HANDLING_EVIDENCE" \
  --auth-evidence "point_of_contact=$ER_CONTACT_EVIDENCE" \
  --auth-evidence "emergency_stop=$ER_EMERGENCY_STOP_EVIDENCE"

# --- Receipts: report path + degraded_reasons + tools_run --------------------
"$PY" - "$ER_DB_PATH" "$SLUG" "$TENANT" <<'PYEOF'
import json, sqlite3, sys
db, slug, tenant = sys.argv[1:4]
conn = sqlite3.connect(db); conn.row_factory = sqlite3.Row
eng = conn.execute(
    "SELECT * FROM engagements WHERE client IN (?, ?) ORDER BY created_at DESC LIMIT 1",
    (tenant, slug),
).fetchone()
if eng is None:
    print("RECEIPT: no engagement row found for", slug); sys.exit(1)
payload = json.loads(eng["json_blob"] or "{}")
campaign_id = eng["campaign_id"]
degraded, tools = list(payload.get("degraded_reasons") or []), set()
for r in conn.execute(
    "SELECT f.engine, f.json_blob FROM findings f "
    "JOIN finding_nodes fn ON fn.finding_id = f.finding_id "
    "WHERE fn.node_id IN (?, ?)", (campaign_id, f"node-comp-{campaign_id}"),
):
    blob = json.loads(r["json_blob"] or "{}")
    ctx = blob.get("context") if isinstance(blob.get("context"), dict) else {}
    if ctx.get("discoveredBy") == "guardiant_fallback" or ctx.get("guardiant_degraded") or blob.get("guardiant_degraded"):
        degraded.append(f"guardiant CLI unavailable - AST fallback scan (finding via {r['engine']})")
    mode = str(ctx.get("guardiant_mode") or blob.get("guardiant_mode") or "")
    if mode in ("cli-failed", "fallback_only", "fallback_after_cli_error"):
        degraded.append(f"guardiant_mode={mode}")
    for t in ctx.get("tools_run") or []:
        tools.add(str(t))
    for rc in ctx.get("hunter_receipts") or []:
        if isinstance(rc, dict) and rc.get("tool"):
            tools.add(str(rc["tool"]))
print("== Receipts ==")
print(f"  engagement_id   {eng['engagement_id']}")
print(f"  campaign_id     {campaign_id}")
print(f"  findings        {payload.get('findings', '?')}   posture {payload.get('posture', '?')}/100")
print(f"  report          {payload.get('report_path', eng['json_blob'] and '?')}")
print(f"  trust center    {payload.get('trust_path', '?')}")
print(f"  degraded_reasons {'; '.join(sorted(set(degraded))) or 'none'}")
print(f"  tools_run       {', '.join(sorted(tools)) or 'none (static repo scan — no live-target recon engines ran)'}")
PYEOF

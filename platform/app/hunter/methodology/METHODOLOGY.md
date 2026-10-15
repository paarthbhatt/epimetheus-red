# The Parth Methodology — State-of-the-Art Bug Bounty Framework
## Built for Shopify HackerOne | Synthesized from jhaddix/TBHM, HuntBook 2026, NahamSec, Bugcrowd, Real Shopify Disclosures

> **Core Principle:** Automation narrows the surface. Manual testing finds the money.
> Every automated output MUST be manually verified before any claim is made.

---

## Architecture Overview

```
PHASE 0  →  Scope & Intelligence         [~30 min]  [MANUAL]
PHASE 1  →  Passive Recon               [~1-2 hrs] [AUTO]
PHASE 2  →  Active Enumeration          [~1-2 hrs] [AUTO + MANUAL]
PHASE 3  →  Surface Mapping             [~1 hr]    [AUTO + MANUAL]
PHASE 4  →  Vulnerability Discovery     [ongoing]  [MANUAL-FIRST]
PHASE 5  →  Exploitation & Chaining     [varies]   [MANUAL]
PHASE 6  →  Proof of Concept            [~1 hr]    [MANUAL]
PHASE 7  →  Reporting                   [~1 hr]    [MANUAL]
```

**Token & Time Budget:**
- Automation handles: discovery, enumeration, fingerprinting, pattern matching
- Manual handles: understanding, exploitation, chaining, verification
- Everything automation finds → manually verified before acting on it

---

## PHASE 0 — Scope & Intelligence  🧠  [MANUAL REQUIRED]

> Read before you touch anything. Know the rules better than Shopify's own team.

### 0.1 Scope Classification

From your CSV + JSON:

**Core (Maximum Bounty, CRITICAL allowed):**
| Asset | Priority | Why |
|-------|----------|-----|
| `admin.shopify.com` | 🔴 P1 | Admin panel — auth, IDOR, logic |
| `accounts.shopify.com` | 🔴 P1 | Shopify ID — ATO explicitly critical |
| `partners.shopify.com` | 🔴 P1 | API keys, OAuth, partner logic |
| `shop.app` | 🔴 P1 | Consumer-facing, newer = less tested |
| `*.shopifycs.com` | 🔴 P1 | PCI credit card handling |
| `*.pci.shopifyinc.com` | 🔴 P1 | PCI core |
| `arrive-server.shopifycloud.com` | 🟠 P2 | Package tracking logic |

**Non-Core (Bounty per-case, MEDIUM max):**
| Asset | Priority | Why |
|-------|----------|-----|
| `*.shopifycloud.com` | 🟠 P2 | Wide surface, some dev apps |
| `*.shopify.io` | 🟠 P2 | Dev/test — may have lax auth |
| `*.shopify.com` | 🟡 P3 | Broad — needs impact on myshopify users |
| `shopify.plus` | 🟡 P3 | Mostly marketing site |
| `linkpop.com` | 🟡 P3 | Newer product |
| `shopifyinbox.com` | 🟡 P3 | Messaging product |

**DO NOT TOUCH:**
```
*.email.shopify.com     cdn.shopify.com
livechat.shopify.com    community.shopify.com
community.shopify.dev   investors.shopify.com
academy.shopify.com     supplier-portal.shopifycloud.com
```

### 0.2 Business Logic Intelligence  [MANUAL — 20 min]

Read these before testing:
1. **Past Shopify disclosures** → https://hackerone.com/shopify?type=team#disclosures
2. **Shopify API docs** → https://shopify.dev/docs/api
3. **Shopify Partner docs** → https://shopify.dev/docs/apps

**What You Need to Understand:**
```
- Shopify has TWO identity layers:
    1. Store-level accounts (staff, admin per-store)
    2. Shopify ID (centralized at accounts.shopify.com)
  
- OAuth flow for apps:
    partners.shopify.com → install app → /admin/oauth/authorize

- GraphQL is primary API (not REST):
    POST /admin/api/2025-01/graphql.json
    POST /api/graphql

- Development stores are FREE and essential for testing:
    Create at: https://partners.shopify.com/
```

**Known High-Value Bug Patterns from Real Disclosures:**
```
$22,500 → ATO via POS email update (no verification) + Shopify ID trust flaw
$800    → ATO via skipped email verification on Collabs platform
$500    → Session cookie not invalidated on logout (SSO flows)
Paid    → IDOR on GraphQL BillingDocumentDownload + BillDetails queries
Paid    → IDOR via HTTP method verb tampering (OPTIONS→GET) on coupon API
```

> ⚠️ **MANUAL DECISION POINT:** Choose your attack vector BEFORE starting.
> Don't scatter. Pick ONE and go deep. Recommended: ATO/Auth or IDOR on GraphQL.

---

## PHASE 1 — Passive Reconnaissance  [AUTO]

> Zero interaction with target. OSINT only.

### 1.1 Subdomain Enumeration

Run all three, merge, deduplicate:

```bash
# Certificate Transparency (no tools needed)
curl -s "https://crt.sh/?q=%.shopify.com&output=json" | \
  python -c "import sys,json; data=json.load(sys.stdin); [print(e['name_value']) for e in data]" | \
  grep -v "^\*\." | sort -u > subs_crt.txt

# Chaos dataset (ProjectDiscovery public recon data)
curl -s "https://chaos-data.projectdiscovery.io/index.json" | \
  python -c "import sys,json; [print(p['URL']) for p in json.load(sys.stdin) if 'shopify' in p.get('name','').lower()]"

# SecurityTrails (free tier, requires signup)
# https://securitytrails.com/list/apex_domain/shopify.com
```

**If Go tools installed (faster):**
```bash
subfinder -d shopify.com -silent -all -recursive -o subfinder_subs.txt
amass enum -passive -d shopify.com -o amass_subs.txt
cat *_subs.txt | sort -u | anew all_subs.txt
```

**Filter scope:**
```bash
# Remove out-of-scope
grep -vE "(email|cdn|livechat|community|investors|academy|supplier)" all_subs.txt > inscope_subs.txt
```

### 1.2 GitHub Intelligence  [MANUAL — 30 min]

Search GitHub for Shopify secrets and endpoints:

```
# GitHub search queries (do these manually in browser):
org:Shopify "api_key"
org:Shopify "secret_key"
org:Shopify "shopify.com" filename:.env
org:Shopify "ACCESS_TOKEN"
org:Shopify graphql mutation
```

Look for:
- Hardcoded credentials
- Internal API endpoints not in public docs
- GraphQL mutations with interesting operations
- Webhook secret patterns

### 1.3 Wayback Machine Endpoint Discovery  [AUTO]

```bash
# Fetch historical URLs for each high-value target
for domain in admin.shopify.com accounts.shopify.com partners.shopify.com; do
  curl -s "https://web.archive.org/cdx/search/cdx?url=${domain}/*&matchType=domain&output=json&fl=original&collapse=urlkey&limit=5000" | \
    python -c "import sys,json; [print(line[0]) for line in json.load(sys.stdin)[1:]]" >> wayback_urls.txt
done

# Extract unique paths
cat wayback_urls.txt | python -c "
import sys
from urllib.parse import urlparse
paths = set()
for line in sys.stdin:
    p = urlparse(line.strip()).path
    if p and p != '/': paths.add(p)
for p in sorted(paths): print(p)
" > discovered_paths.txt
```

> 👁️ **MANUAL REVIEW:** Skim `discovered_paths.txt` for interesting patterns:
> - `/api/`, `/graphql`, `/internal/`, `/debug/`, `/admin/`
> - Anything with IDs in the path → IDOR candidate
> - OAuth/auth endpoints

---

## PHASE 2 — Active Enumeration  [AUTO + MANUAL]

> Now you touch the target. Careful, rate-limited, professional.

### 2.1 Live Host Detection  [AUTO]

```bash
# Probe with proper redirect handling
python - <<'EOF'
import requests, sys
requests.packages.urllib3.disable_warnings()

subs = open('inscope_subs.txt').read().strip().split('\n')

live = []
for sub in subs:
    for scheme in ['https', 'http']:
        url = f"{scheme}://{sub}"
        try:
            # DO NOT follow redirects — check the actual response
            r = requests.head(url, timeout=4, verify=False, allow_redirects=False)
            status = r.status_code
            location = r.headers.get('Location', '')
            print(f"[{status}] {url} -> {location[:60] if location else ''}")
            if status < 500:
                live.append(f"{url} [{status}]")
            break
        except: pass

with open('live_hosts.txt', 'w') as f:
    f.write('\n'.join(live))
print(f"\n[+] {len(live)} live hosts saved")
EOF
```

> ⚠️ **LESSON LEARNED:** `allow_redirects=False` is critical.
> A 301 redirect ≠ accessible content. Always check the raw response code first.

### 2.2 Technology Fingerprinting  [AUTO]

```bash
# For each live target, check headers and fingerprint
python - <<'EOF'
import requests, json
requests.packages.urllib3.disable_warnings()

targets = [
    "https://admin.shopify.com",
    "https://accounts.shopify.com", 
    "https://partners.shopify.com",
]

for url in targets:
    try:
        r = requests.get(url, timeout=5, verify=False, allow_redirects=True)
        print(f"\n{'='*60}")
        print(f"URL: {r.url}")
        print(f"Status: {r.status_code}")
        print(f"Server: {r.headers.get('Server','')}")
        print(f"X-Powered-By: {r.headers.get('X-Powered-By','')}")
        print(f"Set-Cookie: {[c for c in r.cookies]}")
        print(f"CSP: {r.headers.get('Content-Security-Policy','NOT SET')[:100]}")
        print(f"HSTS: {r.headers.get('Strict-Transport-Security','NOT SET')}")
    except Exception as e:
        print(f"Error on {url}: {e}")
EOF
```

### 2.3 JavaScript Analysis  [AUTO + MANUAL]

**Automated extraction:**
```bash
# Pull JS files from live hosts
python - <<'EOF'
import requests, re
from bs4 import BeautifulSoup

targets = ["https://partners.shopify.com", "https://accounts.shopify.com"]

for url in targets:
    try:
        r = requests.get(url, timeout=5, verify=False)
        soup = BeautifulSoup(r.text, 'html.parser')
        scripts = soup.find_all('script', src=True)
        for s in scripts:
            src = s['src']
            if not src.startswith('http'):
                src = url + src
            print(src)
    except Exception as e:
        print(f"Error: {e}")
EOF
```

> 👁️ **MANUAL REVIEW of JS files** — This is where money hides:
> Look for:
> - API endpoint paths (`/api/v1/`, `/graphql`, `/internal/`)
> - Hardcoded tokens or secrets
> - GraphQL query names (then test them for IDOR)
> - `Authorization` header patterns
> - AWS/GCP service references (SSRF targets)

---

## PHASE 3 — Surface Mapping  [MANUAL]

> This is where you think like Shopify's developers.

### 3.1 Create Your Dev Store  [MANUAL — 15 min, REQUIRED]

```
1. Go to: https://partners.shopify.com/
2. Create a Partner account
3. Create a development store
4. Note your store URL: your-store.myshopify.com
5. Install Burp Suite Certificate in browser
6. Route all traffic through Burp Suite proxy
```

Your dev store gives you:
- Legitimate auth tokens to test with
- A real session to intercept with Burp
- A safe target to test dangerous operations on
- Access to GraphQL API with real credentials

### 3.2 Burp Suite Setup  [MANUAL — 10 min]

```
1. Open Burp Suite (Community or Pro)
2. Set proxy: 127.0.0.1:8080
3. Install Burp CA cert in browser
4. Enable: Extensions → add these:
   - Autorize (authorization testing)
   - Param Miner (parameter discovery)
   - JS Miner (JS secrets extraction)
   - Logger++ (request logging)
5. Set scope to: *.shopify.com, *.shopifycloud.com, shop.app
```

### 3.3 Manual Application Mapping  [MANUAL — 30-60 min]

Walk through each feature of your dev store:
```
- Account creation / login / logout
- Password reset flow
- Email change flow  ← HIGH VALUE (see $22,500 bug)
- OAuth app install flow
- Staff invitation flow  ← HIGH VALUE
- Order creation / management
- Customer management
- Payment/billing flows
- API key generation
- Webhook configuration
```

**In Burp, watch for:**
- GUIDs / IDs in request bodies or URLs
- GraphQL mutations with object IDs
- `user_id`, `store_id`, `customer_id` parameters
- OAuth `state` and `code` parameters
- Session tokens and cookie formats

---

## PHASE 4 — Vulnerability Discovery  [MANUAL-FIRST]

> Rule: Automation generates hypotheses. Manual testing confirms vulnerabilities.

### 4.1 IDOR Testing  [HIGH PRIORITY — Shopify pays well]

**Setup:** Create TWO test accounts (Account A + Account B) in your dev store.

**Manual IDOR Testing in Burp:**

```
1. Log in as Account A
2. Perform any action that creates a resource:
   - Create an order
   - Add a customer
   - Create a discount code
   - Upload a product image

3. Note the resource ID in the response:
   {"id": "gid://shopify/Order/1234567890"}

4. Log in as Account B in another browser
5. Try to access Account A's resource using that ID:
   - Replace your own ID with Account A's ID
   - Try GraphQL queries with Account A's IDs

6. If you get Account A's data while logged in as B = IDOR ✅
```

**GraphQL IDOR template:**
```graphql
# Test in GraphQL Explorer (https://shopify.dev/docs/apps/tools/graphiql-admin-api)
query {
  order(id: "gid://shopify/Order/VICTIM_ORDER_ID") {
    id
    email
    totalPrice
    lineItems(first: 5) {
      edges {
        node { title quantity }
      }
    }
  }
}
```

**Known Shopify GraphQL targets from real disclosures:**
```graphql
BillingDocumentDownload   ← PAID IDOR found here (report #2207248)
BillDetails               ← PAID IDOR found here
customerPaymentMethod     ← test with other user's payment method IDs
customer                  ← test with other customer IDs
order                     ← test with other store's order IDs
```

> 👁️ **MANUAL DECISION:** For each IDOR found:
> - Does it expose another USER's data? → HIGH bounty
> - Does it expose another STORE's data? → CRITICAL bounty
> - Is it just your own data from a different endpoint? → Not a vuln

### 4.2 Authentication & ATO Testing  [CRITICAL PRIORITY — $22,500 bug pattern]

Based on real Shopify disclosures, focus on:

**A) Email Change Without Verification**
```
1. Create dev store with email: attacker@test.com
2. Use Partner Dashboard to create store, click activation link
   → Your email is now "verified" in Shopify systems
3. Find any endpoint that updates email without confirmation:
   - Staff update endpoints
   - Profile update in Burp
   - GraphQL mutations for staff/customer email
4. Update your staff email to victim@test.com
5. Check: was verification sent? Can you now log in as victim?
```

**B) OAuth State Parameter Testing**
```
1. Start OAuth flow: partners.shopify.com → install app
2. Capture: GET /admin/oauth/authorize?client_id=X&state=CSRF_TOKEN
3. Test state parameter:
   - Remove state entirely → does it still work?
   - Replace with attacker-controlled state
   - Reuse an old state token (replay attack)
4. If state is not validated = CSRF on OAuth = ATO vector
```

**C) Session Fixation / Cookie Testing**
```
1. Log in with Shopify ID (accounts.shopify.com)
2. Copy session cookies from Burp
3. Log out
4. Import old cookies in a new browser tab
5. Access accounts.shopify.com → are you still logged in? 
   → If yes: session not invalidated on logout = bug ($500 paid)

6. Also test: SSO flows (Google/Facebook login)
   Old SSO session cookies often persist after logout
```

**D) Shopify ID Creation Flow**
```
1. Create Account A with email A@test.com
2. Verify it → email A@test.com is now "verified" in system
3. Try to create a Shopify ID using a DIFFERENT email
   that you know is "pre-verified" (from another Shopify product)
4. Does it skip email verification? = Bug ($800 pattern)
```

> 👁️ **MANUAL DECISION:** For each auth finding:
> - What is the real-world impact?
> - Can an attacker access another user's account with zero victim interaction? → CRITICAL
> - Does it require victim to be active? → HIGH

### 4.3 Business Logic Testing  [HIGH VALUE]

```
1. Discount/Coupon Logic:
   - Apply same discount code twice
   - Apply discount code from another store
   - Use expired discount codes
   - HTTP method tampering (OPTIONS → GET like the $PAID bug)

2. Price Manipulation:
   - Modify price in Burp before checkout
   - Apply multiple stackable discounts
   - Negative quantity items

3. Payment Flow:
   - Intercept payment confirmation request
   - Replay payment tokens
   - Test race conditions on payment endpoints

4. Inventory Race Conditions:
   - Send 100 simultaneous purchase requests for 1-item stock
   - Use Burp Intruder or Turbo Intruder

5. Staff Permission Bypass:
   - As limited staff, try admin-only GraphQL mutations
   - Check if staff can access billing data
   - Test API scope enforcement
```

**Turbo Intruder (Race Conditions) — Burp Extension:**
```python
# Turbo Intruder script for race condition testing
def queueRequests(target, wordlists):
    engine = RequestEngine(endpoint=target.endpoint,
                          concurrentConnections=30,
                          requestsPerConnection=30,
                          pipeline=False)
    for i in range(30):
        engine.queue(target.req, target.baseInput, gate='race1')
    engine.openGate('race1')

def handleResponse(req, interesting):
    if req.status != 404:
        table.add(req)
```

### 4.4 GraphQL-Specific Testing  [AUTO + MANUAL]

**Introspection (discover all queries/mutations):**
```bash
# Check if introspection is enabled
curl -s -X POST https://partners.shopify.com/api/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{__schema{types{name}}}"}' | python -m json.tool
```

**Automated GraphQL fuzzing:**
```bash
# clairvoyance — reconstruct GraphQL schema without introspection
pip install clairvoyance
python -m clairvoyance -u "https://partners.shopify.com/api/graphql" \
  -H "Cookie: your-session-cookie" -o schema.json -w wordlist.txt
```

> 👁️ **MANUAL REVIEW of schema:**
> Look for mutations you can test with different user's IDs:
> - Any mutation with `id:` argument
> - Any query that returns another user's data
> - Mutations that update sensitive fields (email, password, permissions)

### 4.5 CORS & Header Analysis  [AUTO — but verify manually]

```python
# Test CORS properly (verify manually after)
import requests

target = "https://partners.shopify.com"
test_origins = [
    "https://attacker.com",
    "null",
    "https://shopify.com.attacker.com",   # tricky subdomain
    "https://notshopify.com",
]

session = requests.Session()
# IMPORTANT: use real session cookies from Burp
session.cookies.update({'_session_id': 'YOUR_REAL_SESSION_COOKIE'})

for origin in test_origins:
    r = session.get(target, headers={"Origin": origin}, verify=False)
    acao = r.headers.get('Access-Control-Allow-Origin', 'NOT SET')
    acac = r.headers.get('Access-Control-Allow-Credentials', 'NOT SET')
    print(f"Origin: {origin}")
    print(f"  ACAO: {acao}")
    print(f"  ACAC: {acac}")
    print()
```

> ⚠️ **VALIDATION RULE:** CORS is only a bug if:
> 1. ACAO reflects attacker origin AND ACAC: true
> 2. You can make a PoC that steals data cross-origin
> A CORS misconfiguration without credentials is usually informative only.

### 4.6 Nuclei Targeted Scanning  [AUTO — use carefully]

```bash
# Run ONLY specific, safe templates
nuclei -u https://partners.shopify.com \
  -tags "oauth,token,exposure,misconfig" \
  -severity "medium,high,critical" \
  -rl 10 \
  -timeout 5 \
  -o nuclei_results.txt

# NEVER run: -tags dos, brute, intrusive
```

> 👁️ **MANUAL REVIEW:** Every nuclei finding must be:
> 1. Manually confirmed by visiting the URL
> 2. Understood — why is it a vulnerability?
> 3. PoC created — can you demonstrate real impact?

---

## PHASE 5 — Exploitation & Chaining  [MANUAL]

> The difference between a $500 report and a $22,500 report is chaining.

### 5.1 Chaining Strategy

```
Single bug:
  Low-severity info disclosure → $200-500

Chained bugs:
  Info disclosure (email enumeration) 
  + Email update without verification 
  + Shopify ID trust flaw 
  = Full ATO with zero victim interaction → $22,500
```

**Always ask:** "What does this bug enable when combined with something else?"

```
IDOR (read another user's email)
  + Password reset endpoint (send to attacker's email)
  = Account takeover via IDOR chain

OAuth state bypass (CSRF)
  + OAuth flow (attacker controls victim's app install)
  = Malicious app installed on victim's store

Staff email update (no verification)
  + Shopify ID creation flow
  = Full account takeover ($22,500)
```

### 5.2 Impact Escalation

```
For every vulnerability, maximize impact:
- IDOR on order ID → Read order → Also try: modify order, delete order
- XSS in admin panel → Alert box → Also try: steal admin cookies, keylog
- Auth bypass on one endpoint → Access that endpoint → What else can you do?
```

---

## PHASE 6 — Proof of Concept  [MANUAL]

> A great PoC = 3x faster triage = higher bounty.

### 6.1 PoC Structure

Every PoC must include:

```markdown
## Environment
- Browser: Chrome 125 / Firefox 127
- Accounts: Test Store A (attacker) + Test Store B (victim)
- Store URLs: [your dev stores]
- Date tested: [today]

## Steps to Reproduce
1. [Exact step]
2. [Exact step with exact values]
3. ...
N. Observe: [exact observation]

## Expected Result
[What should happen]

## Actual Result  
[What actually happens — include response body if relevant]

## Impact
[Concrete: "An attacker can access any user's billing invoices
by incrementing the billingDocumentId parameter. This exposes 
merchant financial data without any authentication."]

## Evidence
[Screenshot / Burp request-response / Video]
```

### 6.2 Burp Request Export

In Burp → right-click request → "Copy as curl command"

Include the raw curl command in your report. It lets Shopify reproduce in one click.

---

## PHASE 7 — Reporting  [MANUAL]

> Submit only verified, reproducible, in-scope findings.

### 7.1 Pre-Submission Checklist

```
□ Manually verified (not just automated tool output)
□ Reproducible from a clean state
□ In-scope target confirmed
□ Impact clearly articulated
□ PoC steps work on fresh accounts
□ Not a known/duplicate finding (search H1 disclosures)
□ CVSS estimated
□ Remediation suggested
```

### 7.2 Report Template

```markdown
# [Vuln Type] — [One-line description] — [Affected Domain]

## Summary
[2-3 sentences: what, where, impact]

## Severity: [Critical/High/Medium/Low]
CVSS: [Score] [Vector]

## Affected Assets
[URL(s) from scope]

## Vulnerability Details
[Technical explanation of root cause]

## Steps to Reproduce
[Numbered, exact steps from clean state]

## Impact
[Concrete impact on real users/merchants]

## Evidence
[Screenshots, Burp requests, video]

## Remediation
[What Shopify should fix]
```

### 7.3 Severity Guide (Shopify Context)

| Severity | Examples | Typical Range |
|----------|---------|---------------|
| Critical | ATO, RCE, SQLi, cross-store data access | $5,000–$25,000+ |
| High | IDOR (user data), stored XSS in admin | $2,000–$10,000 |
| Medium | CORS + credentials, auth bypass (limited) | $500–$2,000 |
| Low | Session not invalidated on logout | $200–$800 |

---

## Tool Selection Guide

> Choose tools based on task. Not every tool for every task.

| Task | Tool | Why |
|------|------|-----|
| Subdomain enum | crt.sh (free) → subfinder (if installed) | Speed + coverage |
| Live host detection | Python requests (direct, no redirects) | Control |
| HTTP proxy | **Burp Suite** | Essential for manual testing |
| Auth testing | **Burp Repeater + Autorize** | Compare responses across sessions |
| GraphQL | **GraphQL Voyager, GraphiQL, Clairvoyance** | Schema mapping |
| Race conditions | **Turbo Intruder** (Burp extension) | Precise timing |
| JS analysis | **JS Miner** (Burp), **LinkFinder** | Secret/endpoint extraction |
| Parameter discovery | **Param Miner** (Burp extension) | Find hidden params |
| Nuclei | For: misconfig, exposure templates only | Targeted, not broad |
| FFUF | Content discovery on specific subdomain | When needed |

**Never use:** Raw Python scripts for vulnerability detection (too many false positives).

---

## The Two-Account Rule

> Every test MUST be run with two accounts.

```
Account A = Attacker (your test account)
Account B = Victim (second test account)

ANY finding must prove:
"Account A can access/modify/delete Account B's data"

A 200 response from your OWN data is NOT a vulnerability.
```

---

## Validation Rules (Never Break These)

```
1. HTTP 200 ≠ vulnerability
   - Check: What is the response body?
   - Check: Is this YOUR data or someone else's?
   - Check: Follow redirects manually to see final destination

2. Automated tools find candidates, not vulnerabilities
   - Every tool output → manual verification step
   - Test in Burp with real session cookies

3. Rate limit yourself
   - Max 10 req/sec to any single endpoint
   - Add sleep() between requests
   - Never run scanners without output review

4. Never test on real merchant stores
   - Only test on your own dev stores
   - Only use demo/test payment methods

5. Screenshot everything
   - Before, during, after exploitation
   - Include request/response in Burp
   - Keep timestamps
```

---

## Shopify-Specific Attack Surface

> Things unique to Shopify that automation won't find.

```
1. Cross-store data access
   - Each store is isolated (or should be)
   - Any query that leaks store B's data to store A = CRITICAL

2. Shopify ID vs Store Account confusion
   - Two auth systems = transition points = bugs
   - Look for: verification state reuse, email trust chains

3. Partner Dashboard privilege escalation
   - Partners can create dev stores
   - Can partner actions affect merchant stores?

4. Webhook endpoint security
   - Webhooks can be set to any URL
   - SSRF via webhook URL?

5. App installation OAuth flow
   - State parameter validation
   - Token scope enforcement
   - App can request too many permissions?

6. POS-specific endpoints
   - POS staff update = source of $22,500 bug
   - Check: pos-channel.shopifycloud.com endpoints

7. GraphQL query/mutation authorization
   - Every query: am I allowed to see this?
   - Every mutation: am I allowed to do this?
```

---

## Where to Get Help / Validate Findings

- **Shopify Disclosure Archive:** https://hackerone.com/shopify?type=team#disclosures
- **HackerOne Hacktivity:** https://hackerone.com/hacktivity?filter=type%3Apublic&querystring=shopify
- **Bugcrowd University:** https://www.bugcrowdu.com/
- **PortSwigger Web Academy:** https://portswigger.net/web-security (free labs)
- **GraphQL Security:** https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html

---

## Where Manual Intervention Is Required

```
[MANUAL]  Phase 0 — Reading scope, understanding business logic
[MANUAL]  Phase 1.2 — GitHub dorking and code review
[MANUAL]  Phase 1.3 — Reviewing discovered paths for IDOR patterns
[MANUAL]  Phase 2.2 — Reviewing fingerprinting output
[MANUAL]  Phase 2.3 — Reading JS files for secrets/endpoints
[MANUAL]  Phase 3.1 — Creating dev store (required once)
[MANUAL]  Phase 3.2 — Burp Suite setup and configuration
[MANUAL]  Phase 3.3 — Walking through all app features
[MANUAL]  Phase 4.1 — IDOR testing (two-account verification)
[MANUAL]  Phase 4.2 — All auth/ATO testing
[MANUAL]  Phase 4.3 — Business logic testing
[MANUAL]  Phase 4.4 — Reading GraphQL schema for candidates
[MANUAL]  Phase 4.5 — CORS validation with real session cookies
[MANUAL]  Phase 4.6 — Reviewing ALL nuclei findings
[MANUAL]  Phase 5   — Bug chaining and impact escalation
[MANUAL]  Phase 6   — PoC creation and verification
[MANUAL]  Phase 7   — Report writing and submission
```

---

## Session Startup Checklist

Every time you sit down to hunt:

```
□ 1. Dev store ready at partners.shopify.com
□ 2. Two test accounts created (attacker + victim)
□ 3. Burp Suite proxy running (127.0.0.1:8080)
□ 4. Browser routed through Burp
□ 5. Autorize extension configured (logged in as victim)
□ 6. Scope set in Burp (*.shopify.com, *.shopifycloud.com)
□ 7. Attack vector chosen BEFORE starting
□ 8. Wayback Machine paths for today's target loaded
□ 9. Notepad/notes file open for tracking
□ 10. Shopify H1 disclosure page open for reference
```

---

*Built from: jhaddix/TBHM, HuntBook 2026, NahamSec methodology, Bugcrowd systemic vs manual research,*
*Real Shopify H1 disclosures ($22,500 ATO, $800 ATO, $500 session, GraphQL IDOR)*
*Synthesized: 2026-06-18*

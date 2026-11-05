# Security scanning policy

GitHub rejected native Advanced Security, CodeQL upload, secret scanning and push
protection for this private personal repository because that paid product is not
enabled. Do not describe those native controls as active.

The repository therefore uses controls available on the current plan:

- `.github/workflows/security.yml` runs pinned Semgrep community security rules
  against product/automation code and pinned-checksum Gitleaks scans against the
  current product, scripts, site source and workflows.
- `.github/dependabot.yml` tracks platform Python, site npm, GitHub Actions and
  submodule updates.
- GitHub vulnerability alerts and automated security fixes are enabled for the
  root repository and all five upstream engine repositories.
- Root CI fails on high-severity site dependency advisories.
- The security workflow audits the locked platform Python dependencies and fails
  on any site high/critical advisory. It also fails on any unreviewed Guardiant
  production high/critical advisory.

Historical validation outputs, deliberately vulnerable corpora, test credentials
and submodule source are excluded from the root current-source secret gate because
they contain intentional attack fixtures. Each upstream engine must scan its own
repository. Never place a real credential in a fixture; use unmistakably synthetic
values. If the repository becomes public or Advanced Security is purchased, enable
native secret scanning/push protection and CodeQL in addition to—not instead of—
these gates.

## Time-limited upstream risk acceptance

The Guardiant submodule currently has two high-severity production advisories
that cannot be honestly described as fixed in this root repository:

- `GHSA-mrhx-c7xc-m3w5` (`zod`): the available fix requires the upstream Zod 4
  migration; the existing upstream Dependabot migration does not pass its build.
  Platform workers cap address space, CPU time, input size and wall-clock time.
  Accepted only through **2026-12-01**.
- `GHSA-mrwp-f3q8-3g9p` (`follow-redirects`): this is reachable through
  Guardiant's opt-in PostHog dependency. Epimetheus Red's worker environment does
  not pass `POSTHOG_API_KEY` or `POSTHOG_HOST`, so that transport is inactive.
  Accepted only through **2026-11-17** while the upstream override is updated.

`scripts/audit-guardiant-production.py` enforces those exact IDs and expiry
dates; a new high/critical alert or an expired exception fails CI. Full upstream
development-tool advisories remain the responsibility of each engine repository
and are not misrepresented as root production dependencies.

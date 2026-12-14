# FeedGuard roadmap — December 2026 to February 2027

FeedGuard aims to be a small, reliable, open-source **product-feed regression gate** for online stores, commerce developers and agencies. It answers: what changed since the last trusted export, which changes are dangerous, and what should a maintainer check before publishing the feed?

The CLI, rules, data models, reports, and planned self-hosted interface remain open source under MIT. No account or cloud service should be required for the core functionality. No mandatory telemetry. This roadmap is a proposal, not a release commitment or an assertion of existing users.

## Current baseline (14 December 2026)

- v0.4.0 released; XML/CSV audits, snapshot diffs, price and domain checks, stock transitions, Markdown/CSV/JSON outputs.
- 35 tests passed locally when preparing v0.4.0. GitHub-hosted Actions runs have failed without accessible job logs; CI status is not yet verified.
- Synthetic fixtures and contribution/security documentation exist.
- Real merchant pilots and independent adoption are not yet demonstrated. Production stores are explicitly out of scope until the maintainer authorizes an independent pilot.

## P0 — reliable project and reproducible releases (14–20 December)

- [ ] Diagnose the hosted CI failure from job/runner status and logs; use local source tests as an interim check, never claim remote CI passes without evidence.
- [ ] Restore repeatable testing across supported Python versions and a package install smoke test. Test on representative Windows/macOS/Linux environments as resources permit.
- [ ] Review feed parsing and reporting against malformed/oversized inputs, URL parsing, CSV formula injection, command output, Unicode and errors. Add regression tests for every confirmed fix.
- [ ] Document a stable CLI contract: exit codes, fields, thresholds, rule identifiers, supported sources and output schemas.
- [x] Build an offline wheel and verify installation in a fresh Python virtual environment on Linux (Python 3.12.16).
- [ ] Publish an installable Python package once package name availability, account ownership and publishing setup are verified. Keep PyPI release publishing separate from core tests; no credentials in the repository.
- [ ] Add a sample CI integration, tested example reports, and a concise “first audit in 60 seconds” quickstart.

**Exit criteria:** local tests pass; reproducible source install, package smoke test and an independently verified CI run (or explicit unresolved blocker); walkthrough works from a clean checkout.

## P1 — operational monitoring and real-world pilot (21 December–10 January)

- [ ] Add configurable thresholds by rule and category/brand; include explicit allowlists/exceptions and documented reasons rather than silently hiding findings.
- [ ] Support Atom, TSV and gzip with explicit size limits and deterministic fixture tests; add category and product variant IDs to the normalized schema.
- [ ] Extend diff to changes in category, variant groups, identifiers, descriptions and images; keep sampling and change counts transparent.
- [ ] Add local baseline management: import/approve a known-good snapshot, compare with the next snapshot, preserve history and export a compact incident report. Never automatically approve a failed snapshot.
- [ ] Add secure large-feed parsing/benchmarks; measure 10k, 100k and 500k synthetic products, publish actual timings and memory, not unverified performance claims.
- [x] Establish a deterministic offline sandbox: synthetic XML/CSV catalogs, 15 clean/failure scenarios, local 1,000- and 10,000-product verification runs.
- [ ] Continue validation in the fictional sandbox; no production connections or merchant data. Recruit consenting independent pilots only after the sandbox is stable and the maintainer approves pilot scope.

**Exit criteria:** repeated deterministic sandbox runs over 14 days with documented findings, false positives and fixes; publish a reproducible benchmark. Real adoption remains a separate milestone and is not counted from synthetic activity.

## P2 — accessible web interface and adoption (11–24 January)

- [ ] Deliver a browser-based demo with upload of two sample/local XML/CSV files, report table, rule explanations, filters and export. Process files locally where feasible; if server processing is necessary disclose retention, limits and privacy before upload.
- [ ] Keep the CLI as the source of truth. Use shared fixtures and parity tests between CLI and web; avoid silently divergent rules.
- [ ] Document two real integrations first (prioritize the platforms used by actual pilots, e.g. WooCommerce and a generic CI job). Add Shopify/Vendure guidance based on tested exports.
- [ ] Publish a no-registration demo and a reproducible quickstart; add EN documentation and a UA quickstart.
- [ ] Offer onboarding to 3–5 independent merchants/developers, collect opt-in feedback and triage genuine issues. Do not create fake users, stars, or contributions.

**Exit criteria:** an independent user can audit two files and export findings without maintainer assistance; at least two external pilot teams have completed an audit; three substantive improvement requests or documented pain points are prioritized.

## P3 — scheduled self-hosted operation and community (25 January–14 February)

- [ ] Add a local scheduler/cron example to fetch approved public feeds with bounded downloads, timeouts, limited redirects, host allowlists and no secrets in logs. Avoid implementing an unrestricted URL-fetching endpoint; review SSRF safeguards before any hosted fetching.
- [ ] Add optional Telegram/email/webhook notification adapters with redacted payloads, retries and alert deduplication; credentials remain local.
- [ ] Add machine-readable CI output (SARIF or JUnit), container/self-hosted distribution and versioned rule documentation.
- [ ] Run a second security review, fix confirmed regressions, document supported versions and vulnerability reporting.
- [ ] Stand up genuine community processes: issue templates, good-first-issue labels for real work, public discussion, tested PR review, and a changelog for substantive releases.
- [ ] Publish opt-in case studies with anonymized before/after results; do not publish merchant catalog data or make unsupported claims about prevented losses.

**Exit criteria:** 3–5 independent pilot teams, with at least 2 using it recurrently; 30 days of documented maintainer activity; at least 2 anonymized case studies, working CI or a documented alternate reproducible CI path, public installation instructions, and one valuable contribution/feedback cycle outside the maintainer.

## Beyond February

- Additional feed profiles (marketplaces, multilingual exports), with primary-source rules, clearly distinguished errors vs recommendations.
- Advanced category/brand anomaly detection and configurable history.
- Connectors based on user demand and real test fixtures, not feature count.
- Optional hosted deployment only if demanded; keep the fully usable local core and self-hosted path open.

## How we measure real value

Track monthly active consenting pilot teams, repeat runs, actionable findings, false-positive rate, time to resolution, maintainability, external feedback and public documentation quality. Downloads, stars and forks are supplementary indicators, not targets to manufacture. Collect only aggregate opt-in data; no mandatory telemetry.

Google's [product data specification](https://support.google.com/merchants/answer/7052112?hl=en) is useful for documented rule research, but FeedGuard is independent and not an official platform validator. It cannot guarantee account approval or resolve policy suspensions.

Feedback is welcome: provide a minimal synthetic example, expected behavior, actual behavior, and your workflow. Proposed features are prioritized by recurring needs and security/maintenance cost.

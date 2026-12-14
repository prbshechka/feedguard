# Changelog

## 0.4.0

- Track known availability changes and list products losing or regaining in-stock status.
- Add configurable stock-loss warnings and clear denominators in JSON reports.
- Show stock-loss and recovery counts in text and Markdown reports.

## 0.3.0

- Add readable Markdown audit and comparison reports.
- Export findings as CSV with spreadsheet formula safeguards.
- Keep JSON as a full-fidelity structured representation.
- Make source releases manual-dispatch only while hosted Actions are unavailable.

## 0.2.0

- Add local UTF-8 CSV auditing and mixed XML/CSV snapshot comparisons.
- Reject duplicate or empty CSV headers and inconsistent row lengths.
- Provide equivalent CSV examples and additional regression tests.

## 0.1.1

- Reject malformed hostnames and control characters in product links.
- Normalize IDNA and IP address hosts for reliable URL auditing.
- Simplify CI to run directly from source using the runner's Python, without a build or install step.

## 0.1.0

- Initial local RSS audit and snapshot diff commands.
- Deterministic text and JSON reports and severity-based exit codes.
- Synthetic example feeds, automated tests and GitHub Actions configuration.

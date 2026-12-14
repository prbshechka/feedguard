# FeedGuard sandbox lab

A reproducible test store, not a real merchant or production deployment.
The laboratory generates fictional catalog snapshots using reserved example
domains and runs the real FeedGuard CLI in separate Python processes. All
data are synthetic. It makes no network requests and requires no API keys.

From a repository checkout:

```sh
python -m sandbox_lab --items 1000
python -m sandbox_lab --items 10000 --output-dir lab-output
python -m unittest discover -s tests -v
```

The optional output directory must not exist; it contains generated XML/CSV
fixtures and a JSON report. Otherwise fixtures are temporary and automatically
removed at the end of the run. The lab validates exact finding counts and
CLI statuses (0 clean, 1 configured finding severity, 2 malformed input).
Its own status is 0 only when every scenario matches the expected result.

## Scenario coverage

- Clean CSV, clean XML, equivalent XML/CSV snapshots.
- Mass product removal, price spike, domain change, stock drop.
- Duplicate IDs, invalid price, missing title, invalid GTIN, malformed URL.
- Malformed XML, malformed CSV, ambiguous snapshot comparison.

The lab allows 20–10,000 products. It is an integration regression suite, not
a large-scale stress benchmark or a security sandbox for arbitrary untrusted
code. The core's existing 50 MiB input limit still applies. The generated
catalog is not evidence of independent merchant adoption.

## Initial verification (14 December 2026)

Python 3.12.16, local Linux environment. Both 1,000-product and 10,000-product
runs matched all 15 expected scenarios. A fresh virtual environment passed
all 38 unit/integration tests. An offline wheel was built from source,
installed in that environment and the installed CLI successfully audited the
clean example. GitHub-hosted Actions remains unresolved; these are local results.

Results are reproducible, not a production performance SLA. No live store,
advertising account, or customer data was accessed.

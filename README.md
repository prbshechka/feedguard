# FeedGuard

**Catch product-feed regressions before they reach your shopping campaigns.**

FeedGuard is a small, offline Python CLI for auditing RSS 2.0 XML, CSV, and TSV product feeds and comparing two catalog snapshots. It helps shop owners, agencies and developers identify accidental changes when updating an export or migrating a store.

No API key, account, network connection or runtime dependencies. All examples in this repository are synthetic.

## Quick start

Python 3.10+ is required. From a checkout of this repository:

```sh
python -m feedguard audit examples/before.xml --domain example.com
python -m feedguard diff examples/before.xml examples/after.xml
```

The example diff intentionally contains regressions and returns status 1:
```text
Products: 3 -> 3
Added: 1 | Removed: 1 | Changed: 1
ERROR   MASS_REMOVAL           -: 1 products removed (33.33%)
WARNING PRICE_JUMP             A: Price changed +70.00%
WARNING DOMAIN_CHANGED         A: link host changed
Findings: 3
```

To install locally from source: `python -m pip install .` (build tooling may need internet access).

## What it checks

| Audit | Snapshot comparison |
| --- | --- |
| Required fields and empty feeds | Added and removed product IDs |
| Duplicate identifiers | Configurable bulk-removal threshold |
| Invalid/nonpositive prices | Configurable percentage price changes |
| Sale price inconsistencies | Currency changes |
| URL format and optional domain allowlist | Landing URL hostname changes |
| Availability values | Before/after field values in JSON |
| GTIN check digits and identifier consistency | |

```sh
python -m feedguard audit catalog.xml --domain shop.example.com --fail-on warning
python -m feedguard diff old.xml new.xml --price-threshold 15 --removal-threshold 5 --format json
```

The removal percentage is relative to the older snapshot. Price changes are measured relative to the previous positive price, in the same currency. Removal events at or above the threshold are errors; price and domain changes are warnings. Domain allowlists permit subdomains; image hosts are excluded from that allowlist to accommodate CDNs.

### CSV, TSV, and mixed-format snapshots

```sh
python -m feedguard audit examples/before.csv --domain example.com
python -m feedguard diff examples/before.xml examples/after.tsv --format json
```

Use commas for `.csv` and tabs for `.tsv`. Both formats use UTF-8 (optional BOM) and product field names such as `id`, `title`, `link`, `price`, and `availability` as headers. Unknown columns are ignored. Duplicate or empty headers and inconsistent row lengths are rejected. You can compare XML, CSV, and TSV snapshots when they use the same product IDs.

### Availability monitoring

```sh
python -m feedguard diff approved.xml generated.xml --stock-threshold 15 --format json
```

The diff reports products that lost or regained in-stock status and counts
valid availability transitions. The stock-loss percentage is calculated among
previously in-stock product IDs present in both snapshots with valid
availability in both. Removed IDs are tracked separately; missing or invalid
availability is excluded from this percentage (run an audit to detect it).
The default stock-loss warning threshold is 25%.

### Share audit results

```sh
python -m feedguard audit catalog.xml --format markdown > audit.md
python -m feedguard diff approved.xml generated.xml --format csv > findings.csv
```

Markdown reports include counts and a readable findings table. CSV output includes finding severity, code, product ID and message for spreadsheet review; use JSON for the complete structured diff including field values. Formula-like cells are prefixed with an apostrophe as a spreadsheet safety measure. This changes their display representation; JSON retains the original values.

### CI integration

Run an audit against a generated artifact before publishing it. Keep a previously approved feed to compare against:

```sh
python -m feedguard audit generated.xml --domain shop.example.com --format json --fail-on warning
python -m feedguard diff approved.xml generated.xml --format json --fail-on warning
```

Exit codes: **0** success; **1** findings at or above the selected severity; **2** input or usage error. Use `--fail-on never` for non-blocking reports; malformed input still fails.

### Scope and limitations

- Supports local UTF-8 CSV (.csv) and TSV (.tsv) with an id column and product field headers, and RSS 2.0 XML, including Google product namespace fields and unqualified fields. It rejects DTD/entity declarations and inputs over 50 MiB.
- It never fetches links, verifies inventory on landing pages, sends catalog data to third parties, or modifies feeds.
- This is a general data-quality and regression tool, **not an official Google Merchant Center validator**. It does not establish authenticity, platform eligibility, advertising policy compliance, or account approval. Missing identifiers may be legitimate, depending on the product.
- It is an initial release. Atom, streaming parsing, policy-specific rule packs and richer reports are not implemented.

## Offline sandbox

Run the real CLI against a deterministic fictional store with 15 regression scenarios:

```sh
python -m sandbox_lab --items 1000
python -m sandbox_lab --items 10000 --output-dir lab-output
```

See [the sandbox guide](sandbox_lab/README.md) for expected findings, verification results and limitations. No network access, real merchant data, credentials or production deployment is involved.

## Development

```sh
python -m unittest discover -s tests -v
```

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md), [ROADMAP.md](ROADMAP.md), and [SECURITY.md](SECURITY.md).

Licensed under [MIT](LICENSE).

## Source releases

Maintainers can publish source snapshots without building a wheel or installing
runtime dependencies. The **Publish source releases** GitHub Actions workflow
runs only on main via manual dispatch.
It verifies each listed commit's package version and runs its tests directly
from source. GitHub then provides source archives for each published tag.

The release manifest lists exact commit SHAs for historical snapshots. A null
target means the triggering commit; maintainers should replace it with the
published commit SHA when preparing the next release. Existing tags are never
moved. This workflow still requires an available GitHub-hosted runner.

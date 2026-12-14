"""Run the real CLI against synthetic catalog scenarios; never access a network."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from xml.sax.saxutils import escape

FIELDS = ("id", "title", "description", "link", "image_link", "price",
          "availability", "brand", "gtin", "mpn")
DOMAIN = "sandbox.example"
ROOT = Path(__file__).resolve().parents[1]

def catalog(count):
    return [
        {"id": f"SKU-{i:06d}", "title": f"Sample product {i}",
         "description": "Synthetic fixture; not a real product",
         "link": f"https://{DOMAIN}/products/{i}",
         "image_link": f"https://images.{DOMAIN}/{i}.png",
         "price": "100.00 USD", "availability": "in_stock",
         "brand": "Example Lab", "gtin": "", "mpn": f"MPN-{i:06d}"}
        for i in range(count)
    ]

def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

def write_xml(path, rows):
    with path.open("w", encoding="utf-8") as handle:
        handle.write('<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel>\n')
        for row in rows:
            handle.write("<item>" + "".join(
                f"<g:{field}>{escape(row[field])}</g:{field}>" for field in FIELDS
            ) + "</item>\n")
        handle.write("</channel></rss>\n")

def changed(rows, start, count, field, value):
    return [dict(row, **{field: value}) if start <= i < start + count else dict(row)
            for i, row in enumerate(rows)]

def execute(name, args, expected_exit, expected_codes):
    start = time.perf_counter()
    try:
        result = subprocess.run([sys.executable, "-m", "feedguard", *map(str, args),
                                 "--format", "json", "--fail-on", "warning"],
                                cwd=ROOT, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {"scenario": name, "passed": False, "expected_exit": expected_exit,
                "actual_exit": None, "expected_findings": dict(expected_codes),
                "actual_findings": {}, "elapsed_seconds": round(time.perf_counter() - start, 3),
                "feed_error": "CLI timed out"}
    output = None
    if result.stdout:
        try:
            output = json.loads(result.stdout)
        except json.JSONDecodeError:
            pass
    findings = output.get("findings") if isinstance(output, dict) else None
    valid_output = isinstance(findings, list) and all(
        isinstance(f, dict) and isinstance(f.get("code"), str) for f in findings
    )
    codes = Counter(f["code"] for f in findings) if valid_output else Counter()
    ok = (result.returncode == expected_exit and codes == Counter(expected_codes)
          and (valid_output if expected_exit != 2 else bool(result.stderr) and not result.stdout.strip()))
    return {"scenario": name, "passed": ok, "expected_exit": expected_exit,
            "actual_exit": result.returncode, "expected_findings": dict(expected_codes),
            "actual_findings": dict(codes), "elapsed_seconds": round(time.perf_counter() - start, 3),
            "feed_error": result.stderr.strip() if expected_exit == 2 else
                          ("Missing or malformed findings in CLI JSON" if not valid_output else "")}

def run(root, count):
    rows = catalog(count)
    base = root / "baseline.csv"
    base_xml = root / "baseline.xml"
    write_csv(base, rows)
    write_xml(base_xml, rows)
    removed_n = count // 5
    price_n = max(1, count // 10)
    stock_n = count // 3
    paths = {}
    fixtures = {
        "missing_products": rows[removed_n:],
        "price_jump": changed(rows, 0, price_n, "price", "175.00 USD"),
        "domain_migration": changed(rows, 0, price_n, "link", "https://legacy.example/product"),
        "stock_loss": changed(rows, 0, stock_n, "availability", "out_of_stock"),
        "duplicate_id": rows + [rows[0]],
        "invalid_price": changed(rows, 0, 1, "price", "-1 USD"),
        "missing_title": changed(rows, 0, 1, "title", ""),
        "invalid_gtin": changed(rows, 0, 1, "gtin", "12345678"),
        "malformed_url": changed(rows, 0, 1, "link", "javascript:invalid"),
    }
    for name, fixture in fixtures.items():
        paths[name] = root / f"{name}.csv"
        write_csv(paths[name], fixture)
    bad_xml = root / "malformed.xml"
    bad_xml.write_text("<rss><channel><item>", encoding="utf-8")
    bad_csv = root / "malformed.csv"
    bad_csv.write_text('id,title\n1,"unterminated', encoding="utf-8")
    scenarios = [
        ("baseline_csv", ["audit", base, "--domain", DOMAIN], 0, {}),
        ("baseline_xml", ["audit", base_xml, "--domain", DOMAIN], 0, {}),
        ("unchanged_cross_format", ["diff", base, base_xml], 0, {}),
        ("mass_removal", ["diff", base, paths["missing_products"]], 1, {"MASS_REMOVAL": 1}),
        ("price_jump", ["diff", base, paths["price_jump"]], 1, {"PRICE_JUMP": price_n}),
        ("domain_migration", ["diff", base, paths["domain_migration"]], 1, {"DOMAIN_CHANGED": price_n}),
        ("stock_loss", ["diff", base, paths["stock_loss"]], 1, {"STOCK_DROP": 1}),
        ("duplicate_id", ["audit", paths["duplicate_id"]], 1, {"DUPLICATE_ID": 2}),
        ("invalid_price", ["audit", paths["invalid_price"]], 1, {"INVALID_PRICE": 1}),
        ("missing_title", ["audit", paths["missing_title"]], 1, {"MISSING_FIELD": 1}),
        ("invalid_gtin", ["audit", paths["invalid_gtin"]], 1, {"INVALID_GTIN": 1}),
        ("malformed_url", ["audit", paths["malformed_url"]], 1, {"INVALID_URL": 1}),
        ("malformed_xml", ["audit", bad_xml], 2, {}),
        ("malformed_csv", ["audit", bad_csv], 2, {}),
        ("ambiguous_diff", ["diff", base, paths["duplicate_id"]], 2, {}),
    ]
    results = [execute(*case) for case in scenarios]
    return {"synthetic_only": True, "catalog_products": count,
            "passed": sum(r["passed"] for r in results), "total": len(results),
            "scenarios": results}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=int, default=1000, help="Synthetic catalog size (20–10000)")
    parser.add_argument("--output-dir", type=Path, help="Create a NEW directory for generated fixtures and report")
    args = parser.parse_args(argv)
    if not 20 <= args.items <= 10000:
        parser.error("--items must be between 20 and 10000")
    if args.output_dir:
        try:
            args.output_dir.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            parser.error("--output-dir must not already exist")
        root = args.output_dir.resolve()
        report = run(root, args.items)
        (root / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    else:
        with tempfile.TemporaryDirectory(prefix="feedguard-lab-") as tmp:
            report = run(Path(tmp), args.items)
    print(json.dumps(report, indent=2))
    return int(report["passed"] != report["total"])

if __name__ == "__main__":
    raise SystemExit(main())

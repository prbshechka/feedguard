import argparse
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
import json
import sys
from .core import FeedError, audit, compare, read_feed
from . import __version__
from .report import csv_report, markdown_report

def threshold(raw):
    try:
        value = Decimal(raw)
        if not value.is_finite() or value < 0:
            raise ValueError
        return value
    except (ValueError, InvalidOperation):
        raise argparse.ArgumentTypeError("expected finite nonnegative number")

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline RSS XML, CSV, and TSV product-feed quality checks")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("audit", help="Check one XML, CSV, or TSV file")
    check.add_argument("feed")
    check.add_argument("--domain", action="append", default=[], help="Allowed landing-page domain (repeatable)")
    diff = commands.add_parser("diff", help="Compare two snapshots")
    diff.add_argument("before")
    diff.add_argument("after")
    diff.add_argument("--price-threshold", type=threshold, default=Decimal("20"))
    diff.add_argument("--removal-threshold", type=threshold, default=Decimal("10"))
    diff.add_argument("--stock-threshold", type=threshold, default=Decimal("25"),
                      help="Warn if previously in-stock products lose in-stock status (percent)")
    for command in (check, diff):
        command.add_argument("--format", choices=["text", "json", "markdown", "csv"], default="text")
        command.add_argument("--fail-on", choices=["error", "warning", "never"], default="error")
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            rows = read_feed(args.feed)
            result = {"item_count": len(rows), "findings": [asdict(f) for f in audit(rows, args.domain)]}
        else:
            result = compare(read_feed(args.before), read_feed(args.after),
                             args.price_threshold, args.removal_threshold, args.stock_threshold)
    except FeedError as exc:
        print(f"feedguard: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.format == "markdown":
        print(markdown_report(result), end="")
    elif args.format == "csv":
        print(csv_report(result), end="")
    else:
        if args.command == "audit":
            print(f"Products: {result['item_count']}")
        else:
            print(f"Products: {result['before_count']} -> {result['after_count']}")
            print(f"Added: {len(result['added'])} | Removed: {len(result['removed'])} | Changed: {len(result['changed'])}")
            stock = result["stock"]
            print(f"Stock lost: {len(stock['lost_in_stock'])} ({stock['loss_percent']}%) | Restored: {len(stock['restored_in_stock'])}")
        findings = result["findings"]
        for f in findings:
            print(f"{f['severity'].upper():7} {f['code']:22} {f['item']}: {f['message']}")
        print(f"Findings: {len(findings)}")
    severities = {f["severity"] for f in result["findings"]}
    return int(args.fail_on != "never" and ("error" in severities or
               args.fail_on == "warning" and "warning" in severities))

if __name__ == "__main__":
    raise SystemExit(main())

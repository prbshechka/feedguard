"""Offline RSS 2.0 product-feed auditing and snapshot comparison."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, asdict
from decimal import Decimal
from pathlib import Path
import re
import ipaddress
import csv
import io
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

G = "{http://base.google.com/ns/1.0}"
FIELDS = ("id", "title", "description", "link", "image_link", "price", "availability",
          "brand", "gtin", "mpn", "identifier_exists", "mobile_link", "ads_redirect",
          "canonical_link", "sale_price")
REQUIRED = ("id", "title", "description", "link", "image_link", "price", "availability")
AVAILABILITY = {"in_stock", "out_of_stock", "preorder", "backorder"}
MAX_BYTES = 50 * 1024 * 1024
PRICE = re.compile(r"([0-9]+(?:\.[0-9]{1,2})?) ([A-Z]{3})\Z")

class FeedError(ValueError):
    """Invalid, unsupported or unreadable input."""

@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    item: str
    message: str

def _read_text(path: str | Path) -> str:
    try:
        with open(path, "rb") as file:
            raw = file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise FeedError("Feed exceeds 50 MiB limit")
        return raw.decode("utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise FeedError(str(exc)) from exc


def _read_delimited(path: str | Path, delimiter: str, format_name: str) -> list[dict[str, str]]:
    """Read UTF-8 tabular data with product field names as headers."""
    try:
        reader = csv.reader(io.StringIO(_read_text(path), newline=""), delimiter=delimiter, strict=True)
        headers = [header.strip() for header in next(reader, [])]
        if not headers or "id" not in headers:
            raise FeedError(f"{format_name} requires an id column")
        if any(not header for header in headers) or len(set(headers)) != len(headers):
            raise FeedError(f"{format_name} headers must be unique and nonempty")
        items = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise FeedError(f"{format_name} row ending on line {reader.line_num} has wrong field count")
            values = dict(zip(headers, row))
            items.append({field: values.get(field, "").strip() for field in FIELDS})
        return items
    except csv.Error as exc:
        raise FeedError(str(exc)) from exc


def read_feed(path: str | Path) -> list[dict[str, str]]:
    """Read local UTF-8 CSV, TSV, or RSS XML."""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return _read_delimited(path, ",", "CSV")
    if suffix == ".tsv":
        return _read_delimited(path, "\t", "TSV")
    try:
        xml = _read_text(path)
        if "\x00" in xml or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml, re.I):
            raise FeedError("DTD, entity declarations and NUL bytes are not supported")
        root = ET.fromstring(xml)
    except (OSError, UnicodeError, ET.ParseError) as exc:
        raise FeedError(str(exc)) from exc
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        raise FeedError("Expected RSS 2.0 with a channel")
    items = []
    for node in channel.findall("item"):
        item = {}
        for field in FIELDS:
            child = node.find(G + field)
            if child is None:
                child = node.find(field)
            item[field] = "".join(child.itertext()).strip() if child is not None else ""
        items.append(item)
    return items

def price(value: str) -> tuple[Decimal, str] | None:
    match = PRICE.fullmatch(value)
    if not match:
        return None
    return Decimal(match[1]), match[2]

def hostname(value: str) -> str | None:
    try:
        url = urlsplit(value)
        if (url.scheme not in {"http", "https"} or not url.hostname or url.username
                or url.password or "\\" in value or any(c.isspace() or ord(c) < 32 for c in value)):
            return None
        _ = url.port
        host = url.hostname.lower().rstrip(".")
        try:
            return ipaddress.ip_address(host).compressed
        except ValueError:
            labels = host.encode("idna").decode("ascii").split(".")
            if len(".".join(labels)) > 253 or any(
                    not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                    for label in labels):
                return None
            return ".".join(labels)
    except (ValueError, UnicodeError):
        return None

def valid_gtin(value: str) -> bool:
    if len(value) not in (8, 12, 13, 14) or not re.fullmatch(r"[0-9]+", value):
        return False
    total = sum(int(c) * (3 if i % 2 == 0 else 1)
                for i, c in enumerate(reversed(value[:-1])))
    return (10 - total % 10) % 10 == int(value[-1])

def audit(items: list[dict[str, str]], domains: list[str] | None = None) -> list[Finding]:
    """Report deterministic data-quality findings, not platform compliance."""
    findings = []
    allowed = {d.lower().rstrip(".") for d in (domains or [])}
    seen = Counter(row.get("id", "") for row in items if row.get("id"))
    if not items:
        findings.append(Finding("error", "EMPTY_FEED", "-", "No product items found"))
    for i, row in enumerate(items, 1):
        item = row.get("id") or f"row:{i}"
        def add(severity, code, message):
            findings.append(Finding(severity, code, item, message))
        for field in REQUIRED:
            if not row.get(field):
                add("error", "MISSING_FIELD", f"Missing {field}")
        if row.get("id") and seen[item] > 1:
            add("error", "DUPLICATE_ID", "Product identifier is not unique")
        for field in ("link", "image_link", "mobile_link", "ads_redirect", "canonical_link"):
            if not row.get(field):
                continue
            host = hostname(row[field])
            if host is None:
                add("error", "INVALID_URL", f"Invalid URL in {field}")
            elif allowed and field != "image_link" and not any(
                    host == d or host.endswith("." + d) for d in allowed):
                add("warning", "UNEXPECTED_DOMAIN", f"{field} uses {host}")
        p = price(row.get("price", ""))
        if row.get("price") and (p is None or p[0] <= 0):
            add("error", "INVALID_PRICE", "Expected positive amount and three-letter currency")
        if row.get("sale_price"):
            sale = price(row["sale_price"])
            if sale is None or sale[0] <= 0:
                add("error", "INVALID_SALE_PRICE", "Malformed or nonpositive sale price")
            elif p and (sale[1] != p[1] or sale[0] >= p[0]):
                add("warning", "SALE_PRICE_CONFLICT", "Sale price should be lower and in same currency")
        if row.get("availability") and row["availability"] not in AVAILABILITY:
            add("error", "INVALID_AVAILABILITY", "Unrecognized availability value")
        if row.get("gtin") and not valid_gtin(row["gtin"]):
            add("warning", "INVALID_GTIN", "GTIN length, digits or check digit is invalid")
        if row.get("identifier_exists", "").lower() in {"yes", "true"} and not (
                row.get("gtin") or (row.get("brand") and row.get("mpn"))):
            add("warning", "IDENTIFIER_INCOMPLETE", "Declared identifiers but GTIN or brand/MPN absent")
    return findings

def compare(before: list[dict[str, str]], after: list[dict[str, str]],
            price_threshold: Decimal = Decimal("20"),
            removal_threshold: Decimal = Decimal("10"),
            stock_threshold: Decimal = Decimal("25")) -> dict:
    """Compare unique, nonempty product IDs. Reject ambiguous snapshots."""
    def index(rows):
        ids = [row.get("id", "") for row in rows]
        if "" in ids or len(ids) != len(set(ids)):
            raise FeedError("Snapshot comparison requires unique, nonempty IDs")
        return dict(zip(ids, rows))
    old, new = index(before), index(after)
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    changes, findings = [], []
    transitions = Counter()
    lost_stock, restored_stock = [], []
    eligible_in_stock = 0
    removed_pct = Decimal(len(removed)) * 100 / len(old) if old else Decimal(0)
    if removed and removed_pct >= removal_threshold:
        findings.append(Finding("error", "MASS_REMOVAL", "-",
                                f"{len(removed)} products removed ({removed_pct:.2f}%)"))
    for item in sorted(old.keys() & new.keys()):
        a, b = old[item], new[item]
        av_before, av_after = a.get("availability", ""), b.get("availability", "")
        if av_before in AVAILABILITY and av_after in AVAILABILITY:
            if av_before == "in_stock":
                eligible_in_stock += 1
            if av_before != av_after:
                transitions[(av_before, av_after)] += 1
                if av_before == "in_stock":
                    lost_stock.append(item)
                elif av_after == "in_stock":
                    restored_stock.append(item)
        fields = {f: {"before": a.get(f, ""), "after": b.get(f, "")}
                  for f in FIELDS if a.get(f, "") != b.get(f, "")}
        if not fields:
            continue
        changes.append({"id": item, "fields": fields})
        pa, pb = price(a.get("price", "")), price(b.get("price", ""))
        if pa and pb and pa[1] != pb[1]:
            findings.append(Finding("warning", "CURRENCY_CHANGED", item, "Price currency changed"))
        elif pa and pb and pa[0] > 0 and pa[0] != pb[0]:
            pct = (pb[0] - pa[0]) / pa[0] * 100
            if abs(pct) >= price_threshold:
                findings.append(Finding("warning", "PRICE_JUMP", item, f"Price changed {pct:+.2f}%"))
        for f in ("link", "mobile_link", "ads_redirect", "canonical_link"):
            if a.get(f) and b.get(f) and hostname(a[f]) != hostname(b[f]):
                findings.append(Finding("warning", "DOMAIN_CHANGED", item, f"{f} host changed"))
    stock_pct = Decimal(len(lost_stock)) * 100 / eligible_in_stock if eligible_in_stock else Decimal(0)
    if lost_stock and stock_pct >= stock_threshold:
        findings.append(Finding("warning", "STOCK_DROP", "-",
                                f"{len(lost_stock)} previously in-stock products no longer in stock ({stock_pct:.2f}%)"))
    return {"stock": {"eligible_before_in_stock": eligible_in_stock,
                       "lost_in_stock": lost_stock, "restored_in_stock": restored_stock,
                       "loss_percent": float(round(stock_pct, 2)),
                       "transitions": [{"before": a, "after": b, "count": n}
                                       for (a, b), n in sorted(transitions.items())]},
            "before_count": len(old), "after_count": len(new), "added": added,
            "removed": removed, "changed": changes,
            "findings": [asdict(f) for f in findings]}

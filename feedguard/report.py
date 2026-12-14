"""Human-readable and spreadsheet-friendly finding exports."""
import csv
import html
import io
import re

COLUMNS = ("severity", "code", "item", "message")

def markdown_cell(value):
    value = html.escape(str(value), quote=False)
    value = re.sub(r"([\\\\|`*_{}\[\]()!#])", r"\\\1", value)
    return " ".join(value.splitlines())

def markdown_report(result):
    if "item_count" in result:
        lines = ["# FeedGuard audit", "", f"Products: {result['item_count']}"]
    else:
        lines = ["# FeedGuard comparison", "", f"Products: {result['before_count']} → {result['after_count']}",
                 f"Added: {len(result['added'])} · Removed: {len(result['removed'])} · Changed: {len(result['changed'])}"]
        if "stock" in result:
            stock = result["stock"]
            lines.append(f"Stock lost: {len(stock['lost_in_stock'])} ({stock['loss_percent']}%) · Restored: {len(stock['restored_in_stock'])}")
    findings = result["findings"]
    lines += ["", f"Findings: {len(findings)}", ""]
    if findings:
        lines += ["| Severity | Code | Product | Details |", "| --- | --- | --- | --- |"]
        lines += ["| " + " | ".join(markdown_cell(row[c]) for c in COLUMNS) + " |" for row in findings]
    return "\n".join(lines) + "\n"

def spreadsheet_cell(value):
    """Prefix formula-like values to reduce accidental execution in spreadsheets."""
    value = str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value

def csv_report(result):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in result["findings"]:
        writer.writerow([spreadsheet_cell(row[c]) for c in COLUMNS])
    return output.getvalue()

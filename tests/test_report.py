import contextlib
import csv
import io
from pathlib import Path
import unittest
from feedguard.__main__ import main
from feedguard.report import csv_report, markdown_report

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

class ReportTests(unittest.TestCase):
    def test_clean_markdown(self):
        result = markdown_report({"item_count": 3, "findings": []})
        self.assertIn("Products: 3", result)
        self.assertIn("Findings: 0", result)

    def test_markdown_escaping(self):
        result = markdown_report({"item_count": 1, "findings": [
            {"severity":"warning", "code":"X", "item":"A|B", "message":"<img>\n*(x)*"}]})
        self.assertIn(r"A\|B", result)
        self.assertIn("&lt;img&gt;", result)
        self.assertNotIn("<img>", result)

    def test_csv_escaping(self):
        result = csv_report({"findings":[{"severity":"warning","code":"X","item":"=SUM(1,2)","message":"One, two"}]})
        rows = list(csv.reader(io.StringIO(result)))
        self.assertEqual(rows[1][2], "'=SUM(1,2)")
        self.assertEqual(rows[1][3], "One, two")

    def test_cli_markdown(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            status = main(["diff", str(EXAMPLES/"before.xml"), str(EXAMPLES/"after.xml"), "--format", "markdown"])
        self.assertEqual(status, 1)
        self.assertIn("MASS\\_REMOVAL", out.getvalue())

    def test_cli_csv(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            status = main(["audit", str(EXAMPLES/"before.csv"), "--format", "csv"])
        self.assertEqual(status, 0)
        self.assertEqual(out.getvalue(), "severity,code,item,message\n")

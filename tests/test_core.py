import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from decimal import Decimal
from feedguard.core import audit, compare, read_feed, FeedError, valid_gtin, hostname
from feedguard.__main__ import main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

class FeedTests(unittest.TestCase):
    def setUp(self):
        self.before = read_feed(EXAMPLES / "before.xml")
        self.after = read_feed(EXAMPLES / "after.xml")

    def codes(self, rows, domains=None):
        return {f.code for f in audit(rows, domains)}

    def test_clean(self):
        self.assertEqual(audit(self.before, ["example.com"]), [])

    def test_empty(self):
        self.assertIn("EMPTY_FEED", self.codes([]))

    def test_required(self):
        self.assertIn("MISSING_FIELD", self.codes([{"id":"x"}]))

    def test_duplicate(self):
        self.assertIn("DUPLICATE_ID", self.codes(self.before + self.before))

    def test_invalid_price(self):
        for value in ("-2 USD", "12", "0 USD", "NaN USD"):
            self.assertIn("INVALID_PRICE", self.codes([dict(self.before[0], price=value)]))

    def test_sale_conflict(self):
        self.assertIn("SALE_PRICE_CONFLICT", self.codes([dict(self.before[0], sale_price="20.00 USD")]))

    def test_availability(self):
        self.assertIn("INVALID_AVAILABILITY", self.codes([dict(self.before[0], availability="unknown")]))

    def test_domain_boundary(self):
        self.assertIn("UNEXPECTED_DOMAIN", self.codes([dict(self.before[0], link="https://notexample.com")], ["example.com"]))

    def test_url(self):
        for url in ("javascript:alert(1)", "https://u:p@example.com", "https://example.com:bad", "https://ex ample.com"):
            self.assertIsNone(hostname(url))

    def test_malformed_host(self):
        for url in ("https://evil%2eexample.com", "https://-bad.example", "https://bad..example", "https://example.com\\other", "https://exa\nmple.com"):
            self.assertIsNone(hostname(url), url)

    def test_international_host(self):
        self.assertEqual(hostname("https://bücher.example"), "xn--bcher-kva.example")

    def test_gtin(self):
        self.assertTrue(valid_gtin("4006381333931"))
        self.assertFalse(valid_gtin("4006381333932"))
        self.assertFalse(valid_gtin("abc"))

    def test_identifier(self):
        self.assertIn("IDENTIFIER_INCOMPLETE", self.codes([dict(self.before[0], identifier_exists="yes")]))

    def test_diff(self):
        result = compare(self.before, self.after)
        self.assertEqual(result["added"], ["D"])
        self.assertEqual(result["removed"], ["B"])
        self.assertEqual([x["id"] for x in result["changed"]], ["A"])
        self.assertEqual({f["code"] for f in result["findings"]}, {"MASS_REMOVAL", "PRICE_JUMP", "DOMAIN_CHANGED"})

    def test_threshold(self):
        result = compare(self.before, self.after, Decimal("80"), Decimal("40"))
        self.assertEqual({f["code"] for f in result["findings"]}, {"DOMAIN_CHANGED"})

    def test_ambiguous(self):
        with self.assertRaises(FeedError):
            compare(self.before * 2, self.after)

    def test_invalid_xml(self):
        for content in ("<rss>", "<notrss/>", '<!DOCTYPE rss [<!ENTITY x "x">]><rss/>'):
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "feed.xml"
                path.write_text(content)
                with self.assertRaises(FeedError):
                    read_feed(path)

    def test_json_and_exit(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = main(["diff", str(EXAMPLES/"before.xml"), str(EXAMPLES/"after.xml"), "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())["removed"], ["B"])

    def test_bad_input_exit(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["audit", "missing.xml"]), 2)

if __name__ == "__main__":
    unittest.main()

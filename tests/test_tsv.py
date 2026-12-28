from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from feedguard.core import FeedError, compare, read_feed

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class TSVTests(unittest.TestCase):
    def read(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.TSV"
            path.write_bytes(content.encode("utf-8"))
            return read_feed(path)

    def test_mixed_format_comparison_matches_csv(self):
        baseline = read_feed(EXAMPLES / "before.xml")
        expected = compare(baseline, read_feed(EXAMPLES / "after.csv"))
        self.assertEqual(compare(baseline, read_feed(EXAMPLES / "after.tsv")), expected)

    def test_bom_leading_zeros_and_quoted_tabs(self):
        row = self.read('\ufeffid\ttitle\r\n0001\t"A\tB"\r\n')[0]
        self.assertEqual(row["id"], "0001")
        self.assertEqual(row["title"], "A\tB")

    def test_malformed_input(self):
        cases = (
            ("title\nA\n", "TSV requires an id column"),
            ("id\tid\n1\t2\n", "TSV headers must be unique and nonempty"),
            ("id\ttitle\n1\n", "TSV row ending on line 2 has wrong field count"),
            ('id\ttitle\n1\t"unfinished', "unexpected end of data"),
        )
        for content, message in cases:
            with self.subTest(content=content), self.assertRaisesRegex(FeedError, message):
                self.read(content)

    def test_tsv_respects_shared_input_limit(self):
        with patch("feedguard.core.MAX_BYTES", 8), self.assertRaisesRegex(FeedError, "limit"):
            self.read("id\ttitle\n1\tA\n")

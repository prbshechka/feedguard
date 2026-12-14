from pathlib import Path
import tempfile
import unittest
from feedguard.core import FeedError, audit, compare, read_feed

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

class CSVTests(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text(text, encoding="utf-8")
            return read_feed(path)

    def test_equivalence(self):
        self.assertEqual(read_feed(EXAMPLES / "before.csv"), read_feed(EXAMPLES / "before.xml"))
        self.assertEqual(audit(read_feed(EXAMPLES / "before.csv")), [])

    def test_mixed_diff(self):
        result = compare(read_feed(EXAMPLES / "before.xml"), read_feed(EXAMPLES / "after.csv"))
        self.assertEqual(result["added"], ["D"])
        self.assertEqual(result["removed"], ["B"])
        self.assertEqual([x["id"] for x in result["changed"]], ["A"])

    def test_quotes_bom_and_multiline(self):
        rows = self.read('\ufeffid,title,description\n1,"A, B","Line 1\nLine 2"\n')
        self.assertEqual(rows[0]["title"], "A, B")
        self.assertEqual(rows[0]["description"], "Line 1\nLine 2")

    def test_malformed_headers(self):
        for text in ("title\nx\n", "id,id\n1,2\n", "id,\n1,2\n"):
            with self.subTest(text=text), self.assertRaises(FeedError):
                self.read(text)

    def test_malformed_rows(self):
        for text in ('id,title\n1\n', 'id,title\n1,2,3\n', 'id,title\n1,"unterminated'):
            with self.subTest(text=text), self.assertRaises(FeedError):
                self.read(text)

    def test_preserve_identifier(self):
        self.assertEqual(self.read("id,title\n0001,Bottle\n")[0]["id"], "0001")

from decimal import Decimal
import unittest
from feedguard.core import compare

def row(id, status):
    return {"id": id, "availability": status}

class StockTests(unittest.TestCase):
    def test_loss_and_recovery(self):
        old = [row("a","in_stock"), row("b","in_stock"), row("c","out_of_stock")]
        new = [row("a","out_of_stock"), row("b","in_stock"), row("c","in_stock")]
        result = compare(old, new)
        self.assertEqual(result["stock"]["lost_in_stock"], ["a"])
        self.assertEqual(result["stock"]["restored_in_stock"], ["c"])
        self.assertEqual(result["stock"]["loss_percent"], 50.0)
        self.assertEqual(result["stock"]["eligible_before_in_stock"], 2)
        self.assertIn("STOCK_DROP", [f["code"] for f in result["findings"]])

    def test_invalid_and_removed_excluded(self):
        result = compare([row("a","in_stock"),row("b","in_stock"),row("c","in_stock")],
                         [row("a","unknown"),row("b","backorder")])
        self.assertEqual(result["removed"], ["c"])
        self.assertEqual(result["stock"]["eligible_before_in_stock"], 1)
        self.assertEqual(result["stock"]["loss_percent"], 100.0)

    def test_threshold(self):
        old = [row("a","in_stock"),row("b","in_stock")]
        new = [row("a","out_of_stock"),row("b","in_stock")]
        self.assertNotIn("STOCK_DROP", [f["code"] for f in compare(old,new,stock_threshold=Decimal("60"))["findings"]])

    def test_zero_denominator(self):
        result = compare([row("a","preorder")],[row("a","in_stock")])
        self.assertEqual(result["stock"]["loss_percent"], 0.0)
        self.assertEqual(result["stock"]["restored_in_stock"], ["a"])

    def test_transition_counts(self):
        result = compare([row("b","in_stock"),row("a","in_stock")],[row("b","backorder"),row("a","backorder")])
        self.assertEqual(result["stock"]["transitions"], [{"before":"in_stock","after":"backorder","count":2}])

"""
Unit tests for the validator module.

Covers all Testing — Data Aggregation and Grouping checklist items
related to cross-row integrity:
- Conflicting CustomerName / OrderDate on same OrderID
- Duplicate OrderID + ProductName
- First-write-wins behavior
- Case-sensitive matching
"""

import unittest
from decimal import Decimal
from datetime import date

from src.models import LineItem
from src.validator import IntegrityValidator


class TestIntegrityValidator(unittest.TestCase):
    """Tests for cross-row integrity validation."""

    def _make_item(self, order_id="ORD001", customer="John Smith",
                   product="Laptop", order_date=None):
        """Helper to create a LineItem for testing."""
        if order_date is None:
            order_date = date(2024, 3, 15)
        return LineItem(
            order_id=order_id,
            customer_name=customer,
            product_name=product,
            quantity=Decimal("1"),
            unit_price=Decimal("100.00"),
            order_date=order_date,
            line_total=Decimal("100.00")
        )

    def test_first_occurrence_accepted(self):
        """First line for a new OrderID is always accepted."""
        v = IntegrityValidator()
        success, error = v.validate(self._make_item())
        self.assertTrue(success)
        self.assertIsNone(error)

    def test_same_order_different_product_accepted(self):
        """Same OrderID, same customer/date, different product is accepted."""
        v = IntegrityValidator()
        v.validate(self._make_item(product="Laptop"))
        success, error = v.validate(self._make_item(product="Mouse"))
        self.assertTrue(success)
        self.assertIsNone(error)

    def test_multiple_products_same_order(self):
        """Multiple distinct products under the same OrderID all accepted."""
        v = IntegrityValidator()
        products = ["Laptop", "Mouse", "Keyboard", "Monitor"]
        for product in products:
            success, error = v.validate(self._make_item(product=product))
            self.assertTrue(success, f"Failed on product '{product}': {error}")

    def test_conflicting_customer_name(self):
        """Different CustomerName on same OrderID is rejected."""
        v = IntegrityValidator()
        v.validate(self._make_item(customer="John Smith"))
        success, error = v.validate(
            self._make_item(customer="Jane Doe", product="Mouse")
        )
        self.assertFalse(success)
        self.assertIn("CustomerName", error)
        self.assertIn("Jane Doe", error)
        self.assertIn("John Smith", error)
        self.assertIn("ORD001", error)

    def test_conflicting_order_date(self):
        """Different OrderDate on same OrderID is rejected."""
        v = IntegrityValidator()
        v.validate(self._make_item(order_date=date(2024, 3, 15)))
        success, error = v.validate(
            self._make_item(
                product="Mouse",
                order_date=date(2024, 3, 20)
            )
        )
        self.assertFalse(success)
        self.assertIn("OrderDate", error)
        self.assertIn("2024-03-20", error)
        self.assertIn("2024-03-15", error)

    def test_duplicate_order_product(self):
        """Same OrderID + ProductName combination is rejected."""
        v = IntegrityValidator()
        v.validate(self._make_item(product="Laptop"))
        success, error = v.validate(self._make_item(product="Laptop"))
        self.assertFalse(success)
        self.assertIn("Duplicate product", error)
        self.assertIn("Laptop", error)
        self.assertIn("ORD001", error)

    def test_first_write_wins_keeps_first(self):
        """First occurrence is kept; conflicting second line is rejected."""
        v = IntegrityValidator()
        # First line accepted
        success1, _ = v.validate(self._make_item(customer="Eve"))
        self.assertTrue(success1)
        # Second line with different customer rejected
        success2, error2 = v.validate(
            self._make_item(customer="Evil Eve", product="Mouse")
        )
        self.assertFalse(success2)
        # Error references the original (first) customer
        self.assertIn("Eve", error2)

    def test_case_sensitive_customer_matching(self):
        """Customer matching is case-sensitive per Assumption 6."""
        v = IntegrityValidator()
        v.validate(self._make_item(customer="John Smith"))
        success, error = v.validate(
            self._make_item(customer="john smith", product="Mouse")
        )
        self.assertFalse(success)
        self.assertIn("john smith", error)
        self.assertIn("John Smith", error)

    def test_different_order_ids_independent(self):
        """Different OrderIDs are validated independently."""
        v = IntegrityValidator()
        v.validate(self._make_item(
            order_id="ORD001", customer="Charlie", product="Laptop"
        ))
        success, error = v.validate(self._make_item(
            order_id="ORD002", customer="Diana", product="Laptop"
        ))
        self.assertTrue(success)
        self.assertIsNone(error)

    def test_reset_clears_state(self):
        """Reset allows previously seen OrderIDs to be re-registered."""
        v = IntegrityValidator()
        v.validate(self._make_item(customer="Frank"))
        v.reset()
        # After reset, same OrderID with different customer is accepted
        success, error = v.validate(
            self._make_item(customer="Grace", product="Mouse")
        )
        self.assertTrue(success)
        self.assertIsNone(error)


if __name__ == "__main__":
    unittest.main()

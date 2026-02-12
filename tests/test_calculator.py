"""
Unit tests for the calculator module.

Covers Testing — Business Logic and Testing — Data Aggregation checklist items:
- Grouping line items by OrderID
- Order total and discount calculations
- Customer summary aggregation
- Grand total calculations
- Edge cases (free items, rounding, large values, empty input)
"""

import unittest
from decimal import Decimal
from datetime import date

from src.models import LineItem, CustomerSummary
from src.calculator import (
    build_orders, calculate_order_totals_and_discounts,
    build_customer_summaries, calculate_grand_totals
)


class CalculatorTestBase(unittest.TestCase):
    """Base class with helper methods for calculator tests."""

    def _make_item(self, order_id="ORD001", customer="John",
                   product="Laptop", qty="1", price="100.00",
                   d=None):
        """Helper to create a LineItem with calculated line_total."""
        if d is None:
            d = date(2024, 3, 15)
        q = Decimal(qty)
        p = Decimal(price)
        lt = (q * p).quantize(Decimal("0.01"))
        return LineItem(order_id, customer, product, q, p, d, lt)


class TestBuildOrders(CalculatorTestBase):
    """Tests for grouping line items into Order objects."""

    def test_build_orders_grouping(self):
        """Line items with the same OrderID are grouped into one Order."""
        items = [
            self._make_item("ORD001", "John", "Laptop"),
            self._make_item("ORD001", "John", "Mouse"),
            self._make_item("ORD002", "Alice", "Monitor"),
        ]
        orders = build_orders(items)
        self.assertEqual(len(orders), 2)
        self.assertEqual(len(orders[0].line_items), 2)
        self.assertEqual(len(orders[1].line_items), 1)

    def test_build_orders_preserves_order_metadata(self):
        """Order inherits customer_name and order_date from first item."""
        items = [
            self._make_item("ORD001", "John", "Laptop",
                            d=date(2024, 3, 15)),
        ]
        orders = build_orders(items)
        self.assertEqual(orders[0].customer_name, "John")
        self.assertEqual(orders[0].order_date, date(2024, 3, 15))

    def test_build_orders_empty_input(self):
        """Empty list of items produces empty list of orders."""
        orders = build_orders([])
        self.assertEqual(orders, [])

    def test_build_orders_single_item(self):
        """Single line item creates one order with one item."""
        items = [self._make_item()]
        orders = build_orders(items)
        self.assertEqual(len(orders), 1)
        self.assertEqual(len(orders[0].line_items), 1)


class TestOrderTotalsAndDiscounts(CalculatorTestBase):
    """Tests for order total and discount calculations."""

    def test_discount_above_threshold(self):
        """Order total > $500 gets 10% discount."""
        items = [self._make_item("ORD001", "John", "Laptop", "1", "999.99")]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("999.99"))
        self.assertEqual(orders[0].discount, Decimal("100.00"))

    def test_no_discount_below_threshold(self):
        """Order total <= $500 gets no discount."""
        items = [self._make_item("ORD001", "John", "Mouse", "1", "29.99")]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("29.99"))
        self.assertEqual(orders[0].discount, Decimal("0.00"))

    def test_no_discount_exactly_500(self):
        """Order total exactly $500.00 gets NO discount (strictly >)."""
        items = [self._make_item("ORD001", "John", "Item", "5", "100.00")]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("500.00"))
        self.assertEqual(orders[0].discount, Decimal("0.00"))

    def test_discount_multiple_small_items(self):
        """Multiple small items summing to > $500 triggers discount."""
        items = [
            self._make_item("ORD001", "John", "A", "1", "200.00"),
            self._make_item("ORD001", "John", "B", "1", "200.00"),
            self._make_item("ORD001", "John", "C", "1", "101.00"),
        ]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("501.00"))
        self.assertEqual(orders[0].discount, Decimal("50.10"))

    def test_multi_line_order_totals(self):
        """Order total is sum of all line totals within that order."""
        items = [
            self._make_item("ORD001", "John", "Laptop", "1", "999.99"),
            self._make_item("ORD001", "John", "Mouse", "2", "29.99"),
        ]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        # 999.99 + 59.98 = 1059.97
        self.assertEqual(orders[0].order_total, Decimal("1059.97"))

    def test_free_item_zero_contribution(self):
        """Free item (price=0) contributes $0 to order total."""
        items = [
            self._make_item("ORD001", "John", "Laptop", "1", "600.00"),
            self._make_item("ORD001", "John", "Free Case", "1", "0"),
        ]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("600.00"))
        self.assertEqual(orders[0].discount, Decimal("60.00"))

    def test_bankers_rounding_discount(self):
        """Discount calculation uses banker's rounding."""
        # 500.05 * 0.10 = 50.005 -> banker's rounds to 50.00 (even)
        items = [self._make_item("ORD001", "John", "Item", "1", "500.05")]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].discount, Decimal("50.00"))

        # 500.15 * 0.10 = 50.015 -> banker's rounds to 50.02 (even)
        items2 = [self._make_item("ORD002", "John", "Item", "1", "500.15")]
        orders2 = build_orders(items2)
        calculate_order_totals_and_discounts(orders2)
        self.assertEqual(orders2[0].discount, Decimal("50.02"))

    def test_decimal_precision_no_float_errors(self):
        """Decimal arithmetic avoids float precision issues."""
        # 0.1 + 0.2 must equal exactly 0.3 (float would give 0.30000000000000004)
        items = [
            self._make_item("ORD001", "John", "A", "1", "0.10"),
            self._make_item("ORD001", "John", "B", "1", "0.20"),
        ]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertEqual(orders[0].order_total, Decimal("0.30"))

    def test_very_large_values(self):
        """Very large quantity and price values are handled without error."""
        items = [self._make_item("ORD001", "John", "Item", "999999", "999999.99")]
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        self.assertGreater(orders[0].order_total, Decimal("0"))
        self.assertGreater(orders[0].discount, Decimal("0"))


class TestCustomerSummaries(CalculatorTestBase):
    """Tests for customer-level aggregation."""

    def _build_summaries(self, items):
        """Helper to run the full pipeline from items to summaries."""
        orders = build_orders(items)
        calculate_order_totals_and_discounts(orders)
        return build_customer_summaries(orders)

    def test_customer_grouping_multiple_orders(self):
        """Orders from the same customer are grouped together."""
        items = [
            self._make_item("ORD001", "John", "Laptop", "1", "999.99"),
            self._make_item("ORD002", "John", "Keyboard", "1", "79.99"),
        ]
        summaries = self._build_summaries(items)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].customer_name, "John")

    def test_num_orders_is_unique_order_ids(self):
        """Number of orders counts unique OrderIDs, not line items."""
        items = [
            self._make_item("ORD001", "John", "Laptop", "1", "100"),
            self._make_item("ORD001", "John", "Mouse", "1", "50"),
            self._make_item("ORD002", "John", "Keyboard", "1", "80"),
        ]
        summaries = self._build_summaries(items)
        # 3 line items but only 2 unique OrderIDs
        self.assertEqual(summaries[0].num_orders, 2)

    def test_total_items_decimal_quantities(self):
        """Total items correctly sums decimal quantities."""
        items = [
            self._make_item("ORD001", "John", "Fabric", "2.5", "100"),
            self._make_item("ORD002", "John", "Wire", "1.5", "50"),
        ]
        summaries = self._build_summaries(items)
        self.assertEqual(summaries[0].total_items, Decimal("4.0"))

    def test_customer_mixed_discount_orders(self):
        """Customer discount is sum of only discounted order discounts."""
        items = [
            # ORD001: 999.99 > 500 -> discount = 100.00
            self._make_item("ORD001", "John", "Laptop", "1", "999.99"),
            # ORD002: 79.99 <= 500 -> no discount
            self._make_item("ORD002", "John", "Keyboard", "1", "79.99"),
        ]
        summaries = self._build_summaries(items)
        self.assertEqual(summaries[0].gross_total, Decimal("1079.98"))
        self.assertEqual(summaries[0].discount, Decimal("100.00"))
        self.assertEqual(summaries[0].net_total, Decimal("979.98"))

    def test_customers_sorted_alphabetically(self):
        """Customer summaries are sorted alphabetically by name."""
        items = [
            self._make_item("ORD001", "Charlie", "A", "1", "100"),
            self._make_item("ORD002", "Alice", "B", "1", "100"),
            self._make_item("ORD003", "Bob", "C", "1", "100"),
        ]
        summaries = self._build_summaries(items)
        names = [s.customer_name for s in summaries]
        self.assertEqual(names, ["Alice", "Bob", "Charlie"])

    def test_empty_input_produces_empty(self):
        """No line items produces no customer summaries."""
        summaries = self._build_summaries([])
        self.assertEqual(summaries, [])


class TestGrandTotals(CalculatorTestBase):
    """Tests for grand total calculation."""

    def test_grand_total_sums_all_columns(self):
        """Grand total sums all numeric columns across customers."""
        summaries = [
            CustomerSummary("Alice", 1, Decimal("3"), Decimal("399.99"),
                            Decimal("0.00"), Decimal("399.99")),
            CustomerSummary("Bob", 2, Decimal("5"), Decimal("1500.00"),
                            Decimal("150.00"), Decimal("1350.00")),
        ]
        grand = calculate_grand_totals(summaries)
        self.assertEqual(grand.customer_name, "GRAND TOTAL")
        self.assertEqual(grand.num_orders, 3)
        self.assertEqual(grand.total_items, Decimal("8"))
        self.assertEqual(grand.gross_total, Decimal("1899.99"))
        self.assertEqual(grand.discount, Decimal("150.00"))
        self.assertEqual(grand.net_total, Decimal("1749.99"))

    def test_grand_total_empty_summaries(self):
        """Empty summaries list produces zeroed grand total."""
        grand = calculate_grand_totals([])
        self.assertEqual(grand.customer_name, "GRAND TOTAL")
        self.assertEqual(grand.num_orders, 0)
        self.assertEqual(grand.total_items, Decimal("0"))
        self.assertEqual(grand.gross_total, Decimal("0.00"))
        self.assertEqual(grand.discount, Decimal("0.00"))
        self.assertEqual(grand.net_total, Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()

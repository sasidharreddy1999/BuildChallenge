"""
Unit tests for the parser module.

Covers all Testing — String Parsing and Manipulation checklist items:
- Valid record parsing
- Malformed records (wrong fields, empty fields, invalid types)
- Business rule violations (negative/zero quantity, negative price)
- Edge cases (whitespace, decimal quantity, free items, rounding)
"""

import unittest
from decimal import Decimal
from datetime import date

from src.parser import parse_line


class TestParseValidRecord(unittest.TestCase):
    """Tests for successfully parsing valid records."""

    def test_parse_valid_record(self):
        """Standard valid record parses correctly with all fields."""
        success, item = parse_line(
            "ORD001|John Smith|Laptop|2|999.99|2024-03-15", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.order_id, "ORD001")
        self.assertEqual(item.customer_name, "John Smith")
        self.assertEqual(item.product_name, "Laptop")
        self.assertEqual(item.quantity, Decimal("2"))
        self.assertEqual(item.unit_price, Decimal("999.99"))
        self.assertEqual(item.order_date, date(2024, 3, 15))
        self.assertEqual(item.line_total, Decimal("1999.98"))

    def test_decimal_quantity(self):
        """Decimal quantity like 2.5 is accepted and calculated correctly."""
        success, item = parse_line(
            "ORD001|Alice|Fabric|2.5|100.00|2024-03-15", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.quantity, Decimal("2.5"))
        self.assertEqual(item.line_total, Decimal("250.00"))

    def test_free_item_zero_price(self):
        """UnitPrice = 0 is valid (free item) and produces line_total of 0."""
        success, item = parse_line(
            "ORD001|Bob|Free Sample|1|0|2024-03-15", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.unit_price, Decimal("0"))
        self.assertEqual(item.line_total, Decimal("0.00"))

    def test_whitespace_trimming(self):
        """Leading/trailing whitespace on all fields is trimmed."""
        success, item = parse_line(
            "  ORD001 | Jane Doe | Mouse | 3 | 29.99 | 2024-03-15 ", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.order_id, "ORD001")
        self.assertEqual(item.customer_name, "Jane Doe")
        self.assertEqual(item.product_name, "Mouse")
        self.assertEqual(item.quantity, Decimal("3"))
        self.assertEqual(item.unit_price, Decimal("29.99"))
        self.assertEqual(item.order_date, date(2024, 3, 15))

    def test_line_total_calculation(self):
        """Line total is correctly calculated as quantity * unit_price."""
        success, item = parse_line(
            "ORD001|Test|Item|3|33.33|2024-01-01", 1
        )
        self.assertTrue(success)
        # 3 * 33.33 = 99.99
        self.assertEqual(item.line_total, Decimal("99.99"))

    def test_line_total_bankers_rounding(self):
        """Line total uses banker's rounding (round half to even)."""
        # 2.5 * 200.002 = 500.005 -> rounds to 500.00 (even)
        success, item = parse_line(
            "ORD001|Test|Item|2.5|200.002|2024-01-01", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.line_total, Decimal("500.00"))

        # 2.5 * 200.006 = 500.015 -> rounds to 500.02 (even)
        success, item = parse_line(
            "ORD002|Test|Item|2.5|200.006|2024-01-01", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.line_total, Decimal("500.02"))

    def test_large_quantity_integer(self):
        """Large integer quantity is accepted."""
        success, item = parse_line(
            "ORD001|Test|Item|99999|1.00|2024-01-01", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.quantity, Decimal("99999"))

    def test_small_decimal_price(self):
        """Very small decimal price is accepted."""
        success, item = parse_line(
            "ORD001|Test|Item|1|0.01|2024-01-01", 1
        )
        self.assertTrue(success)
        self.assertEqual(item.unit_price, Decimal("0.01"))
        self.assertEqual(item.line_total, Decimal("0.01"))


class TestFieldCountErrors(unittest.TestCase):
    """Tests for wrong number of pipe-delimited fields."""

    def test_too_few_fields(self):
        """Fewer than 6 fields is rejected."""
        success, reason = parse_line("ORD001|John|Laptop|2|999.99", 1)
        self.assertFalse(success)
        self.assertIn("Expected 6 fields, found 5", reason)

    def test_too_many_fields(self):
        """More than 6 fields (e.g., pipe in product name) is rejected."""
        success, reason = parse_line(
            "ORD001|John|USB|C Cable|2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Expected 6 fields, found 7", reason)

    def test_single_field(self):
        """A single value with no pipes is rejected."""
        success, reason = parse_line("just a random string", 1)
        self.assertFalse(success)
        self.assertIn("Expected 6 fields, found 1", reason)


class TestEmptyFieldErrors(unittest.TestCase):
    """Tests for empty fields after trimming."""

    def test_empty_order_id(self):
        """Empty OrderID field is rejected."""
        success, reason = parse_line(
            "|John Smith|Laptop|2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty OrderID", reason)

    def test_empty_customer_name(self):
        """Empty CustomerName field is rejected."""
        success, reason = parse_line(
            "ORD001||Laptop|2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty CustomerName", reason)

    def test_empty_product_name(self):
        """Empty ProductName field is rejected."""
        success, reason = parse_line(
            "ORD001|John Smith||2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty ProductName", reason)

    def test_empty_quantity(self):
        """Empty Quantity field is rejected."""
        success, reason = parse_line(
            "ORD001|John Smith|Laptop||999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty Quantity", reason)

    def test_empty_unit_price(self):
        """Empty UnitPrice field is rejected."""
        success, reason = parse_line(
            "ORD001|John Smith|Laptop|2||2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty UnitPrice", reason)

    def test_empty_order_date(self):
        """Empty OrderDate field is rejected."""
        success, reason = parse_line(
            "ORD001|John Smith|Laptop|2|999.99|", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty OrderDate", reason)

    def test_whitespace_only_field(self):
        """Field with only whitespace is treated as empty after trimming."""
        success, reason = parse_line(
            "ORD001|   |Laptop|2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("Empty CustomerName", reason)


class TestQuantityErrors(unittest.TestCase):
    """Tests for invalid Quantity values."""

    def test_negative_quantity(self):
        """Negative quantity is rejected (regex blocks minus sign)."""
        success, reason = parse_line(
            "ORD001|John|Laptop|-2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_zero_quantity(self):
        """Zero quantity is rejected (must be > 0)."""
        success, reason = parse_line(
            "ORD001|John|Laptop|0|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("positive", reason.lower())

    def test_non_numeric_quantity(self):
        """Non-numeric quantity like 'two' is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|two|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_scientific_notation_quantity(self):
        """Scientific notation in quantity is rejected by regex."""
        success, reason = parse_line(
            "ORD001|John|Laptop|1e2|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_comma_decimal_quantity(self):
        """Comma as decimal separator in quantity is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2,5|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_hex_quantity(self):
        """Hexadecimal quantity is rejected by regex."""
        success, reason = parse_line(
            "ORD001|John|Laptop|0xFF|999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)


class TestUnitPriceErrors(unittest.TestCase):
    """Tests for invalid UnitPrice values."""

    def test_negative_price(self):
        """Negative price is rejected (regex blocks minus sign)."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|-999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_non_numeric_price(self):
        """Non-numeric price is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|abc|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_scientific_notation_price(self):
        """Scientific notation in price is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|9.99e2|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_currency_symbol_in_price(self):
        """Currency symbol in price is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|$999.99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)

    def test_comma_decimal_price(self):
        """Comma as decimal separator in price is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999,99|2024-03-15", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid number", reason)


class TestDateErrors(unittest.TestCase):
    """Tests for invalid OrderDate values."""

    def test_invalid_date_format_slash(self):
        """Date with slashes (MM/DD/YYYY) is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|03/15/2024", 1
        )
        self.assertFalse(success)
        self.assertIn("YYYY-MM-DD", reason)

    def test_invalid_date_format_single_digit(self):
        """Date with single-digit month/day is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|2024-3-5", 1
        )
        self.assertFalse(success)
        self.assertIn("YYYY-MM-DD", reason)

    def test_invalid_date_format_slash_yyyy(self):
        """Date with slashes (YYYY/MM/DD) is rejected."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|2024/03/15", 1
        )
        self.assertFalse(success)
        self.assertIn("YYYY-MM-DD", reason)

    def test_invalid_calendar_date_feb30(self):
        """February 30 is not a valid calendar date."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|2024-02-30", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid calendar date", reason)

    def test_invalid_calendar_date_month13(self):
        """Month 13 is not a valid calendar date."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|2024-13-01", 1
        )
        self.assertFalse(success)
        self.assertIn("not a valid calendar date", reason)

    def test_date_with_timestamp(self):
        """Date with appended timestamp is rejected by regex."""
        success, reason = parse_line(
            "ORD001|John|Laptop|2|999.99|2024-03-15T00:00:00", 1
        )
        self.assertFalse(success)
        self.assertIn("YYYY-MM-DD", reason)


if __name__ == "__main__":
    unittest.main()

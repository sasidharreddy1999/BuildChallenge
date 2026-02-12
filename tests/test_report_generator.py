"""
Unit tests for the report generator module.

Covers all Testing — Formatted Output Generation checklist items:
- Dynamic column alignment
- Currency and items formatting
- Customer name alignment
- Grand total row
- Error log formatting
"""

import unittest
from decimal import Decimal

from src.models import CustomerSummary
from src.report_generator import (
    format_report, format_error_log,
    _format_currency, _format_items
)


class TestCurrencyFormatting(unittest.TestCase):
    """Tests for currency value formatting."""

    def test_currency_formatting(self):
        """Currency values have $ prefix and exactly 2 decimal places."""
        self.assertEqual(_format_currency(Decimal("1999.98")), "$1999.98")
        self.assertEqual(_format_currency(Decimal("0.00")), "$0.00")
        self.assertEqual(_format_currency(Decimal("50.10")), "$50.10")
        self.assertEqual(_format_currency(Decimal("500.00")), "$500.00")

    def test_currency_large_value(self):
        """Large monetary values are formatted without truncation."""
        self.assertEqual(
            _format_currency(Decimal("1000000.99")), "$1000000.99"
        )


class TestItemsFormatting(unittest.TestCase):
    """Tests for total items formatting."""

    def test_items_formatting_trailing_zeros(self):
        """Trailing zeros are dropped from item counts."""
        self.assertEqual(_format_items(Decimal("7")), "7")
        self.assertEqual(_format_items(Decimal("7.0")), "7")
        self.assertEqual(_format_items(Decimal("7.00")), "7")
        self.assertEqual(_format_items(Decimal("2.50")), "2.5")

    def test_items_formatting_decimals_preserved(self):
        """Meaningful decimals are preserved."""
        self.assertEqual(_format_items(Decimal("7.5")), "7.5")
        self.assertEqual(_format_items(Decimal("3.14")), "3.14")

    def test_items_formatting_zero(self):
        """Zero is displayed as '0'."""
        self.assertEqual(_format_items(Decimal("0")), "0")


class TestFormatReport(unittest.TestCase):
    """Tests for the complete report formatting."""

    def _make_summary(self, name, orders, items, gross, discount, net):
        """Helper to create a CustomerSummary."""
        return CustomerSummary(
            name, orders, Decimal(str(items)), Decimal(str(gross)),
            Decimal(str(discount)), Decimal(str(net))
        )

    def _get_report_lines(self, summaries, grand_total):
        """Helper to generate report and split into lines."""
        report = format_report(summaries, grand_total)
        return report.strip().split("\n")

    def test_dynamic_column_alignment(self):
        """All rows have the same length (proper column alignment)."""
        summaries = [
            self._make_summary("Alice", 1, 1, "399.99", "0.00", "399.99"),
            self._make_summary("Bob Johnson", 2, 5, "1500.00", "150.00", "1350.00"),
        ]
        grand = self._make_summary("GRAND TOTAL", 3, 6, "1899.99", "150.00", "1749.99")
        lines = self._get_report_lines(summaries, grand)
        row_lengths = [len(line) for line in lines]
        self.assertEqual(len(set(row_lengths)), 1,
                         f"Row lengths vary: {row_lengths}")

    def test_dynamic_widths_long_name(self):
        """Column widths adapt to very long customer names."""
        summaries = [
            self._make_summary("A Very Long Customer Name", 1, 1,
                               "99.99", "0.00", "99.99"),
        ]
        grand = self._make_summary("GRAND TOTAL", 1, 1, "99.99", "0.00", "99.99")
        lines = self._get_report_lines(summaries, grand)
        self.assertIn("A Very Long Customer Name", lines[2])
        row_lengths = [len(line) for line in lines]
        self.assertEqual(len(set(row_lengths)), 1)

    def test_customer_name_left_aligned(self):
        """Customer names are left-aligned (start at beginning of line)."""
        summaries = [
            self._make_summary("Alice", 1, 1, "99.99", "0.00", "99.99"),
            self._make_summary("Bob", 1, 1, "99.99", "0.00", "99.99"),
        ]
        grand = self._make_summary("GRAND TOTAL", 2, 2, "199.98", "0.00", "199.98")
        lines = self._get_report_lines(summaries, grand)
        # Data rows start at index 2 (after header and separator)
        self.assertTrue(lines[2].startswith("Alice"))
        self.assertTrue(lines[3].startswith("Bob"))

    def test_grand_total_label(self):
        """Grand total row is labeled 'GRAND TOTAL'."""
        summaries = [
            self._make_summary("Alice", 1, 1, "99.99", "0.00", "99.99"),
        ]
        grand = self._make_summary("GRAND TOTAL", 1, 1, "99.99", "0.00", "99.99")
        lines = self._get_report_lines(summaries, grand)
        last_line = lines[-1]
        self.assertIn("GRAND TOTAL", last_line)

    def test_grand_total_row_values(self):
        """Grand total row contains correct summed values."""
        summaries = [
            self._make_summary("Alice", 1, 3, "399.99", "0.00", "399.99"),
            self._make_summary("Bob", 2, 5, "1500.00", "150.00", "1350.00"),
        ]
        grand = self._make_summary("GRAND TOTAL", 3, 8, "1899.99", "150.00", "1749.99")
        lines = self._get_report_lines(summaries, grand)
        last_line = lines[-1]
        self.assertIn("$1899.99", last_line)
        self.assertIn("$150.00", last_line)
        self.assertIn("$1749.99", last_line)

    def test_alphabetical_order_in_report(self):
        """Customers appear in alphabetical order (pre-sorted by caller)."""
        summaries = [
            self._make_summary("Alice", 1, 1, "100", "0", "100"),
            self._make_summary("Bob", 1, 1, "100", "0", "100"),
            self._make_summary("Charlie", 1, 1, "100", "0", "100"),
        ]
        grand = self._make_summary("GRAND TOTAL", 3, 3, "300", "0", "300")
        lines = self._get_report_lines(summaries, grand)
        # Data rows are at indices 2, 3, 4
        self.assertTrue(lines[2].startswith("Alice"))
        self.assertTrue(lines[3].startswith("Bob"))
        self.assertTrue(lines[4].startswith("Charlie"))

    def test_empty_report_structure(self):
        """Empty summaries produce a valid report with header and grand total."""
        grand = self._make_summary("GRAND TOTAL", 0, 0, "0.00", "0.00", "0.00")
        lines = self._get_report_lines([], grand)
        # Header + separator + separator + grand total = 4 lines
        self.assertEqual(len(lines), 4)
        self.assertIn("GRAND TOTAL", lines[-1])
        self.assertIn("$0.00", lines[-1])

    def test_report_has_separators(self):
        """Report contains separator lines of dashes."""
        summaries = [
            self._make_summary("Alice", 1, 1, "100", "0", "100"),
        ]
        grand = self._make_summary("GRAND TOTAL", 1, 1, "100", "0", "100")
        lines = self._get_report_lines(summaries, grand)
        # Line 1 (index 1) and line before grand total should be separators
        self.assertTrue(all(c in "- " for c in lines[1]))
        self.assertTrue(all(c in "- " for c in lines[-2]))


class TestErrorLogFormatting(unittest.TestCase):
    """Tests for error log output formatting."""

    def test_error_log_header_format(self):
        """Error log header contains timestamp and input filename."""
        error_log = format_error_log("orders.txt", "2024-03-15 14:30:00", [])
        self.assertIn("Error Log - Run: 2024-03-15 14:30:00", error_log)
        self.assertIn("Input: orders.txt", error_log)

    def test_error_log_entry_format(self):
        """Each error entry contains line number, raw line, and reason."""
        errors = [
            (3, "ORD001||Laptop|2|999.99|2024-03-15",
             "Empty CustomerName field"),
            (7, "ORD003|Bob|Monitor|-2|399.99|2024-03-15",
             "Quantity '-2' is not a valid number"),
        ]
        error_log = format_error_log("orders.txt", "2024-03-15 14:30:00", errors)
        self.assertIn("Line 3:", error_log)
        self.assertIn("Line 7:", error_log)
        self.assertIn("Empty CustomerName field", error_log)
        self.assertIn("not a valid number", error_log)
        self.assertIn("Total errors: 2", error_log)

    def test_error_log_no_errors(self):
        """No errors produces error file with header and 'No errors found'."""
        error_log = format_error_log("orders.txt", "2024-03-15 14:30:00", [])
        self.assertIn("Error Log - Run:", error_log)
        self.assertIn("No errors found.", error_log)


if __name__ == "__main__":
    unittest.main()

"""
Integration tests for the order processing application.

Tests the full pipeline end-to-end through the run() function:
- Empty files, all malformed, valid files
- Partially valid orders
- Customer exclusion
- CLI argument handling
- Blank line skipping
- Overwrite behavior
"""

import os
import sys
import tempfile
import unittest

from src.main import run, parse_arguments, process_input
from src.file_handler import FileValidationError


class IntegrationTestBase(unittest.TestCase):
    """Base class with helper methods for integration tests."""

    def setUp(self):
        """Create temp directory for test output files."""
        self.temp_dir = tempfile.mkdtemp()
        self.output_path = os.path.join(self.temp_dir, "report.txt")
        self.error_path = os.path.join(self.temp_dir, "errors.txt")
        self._temp_files = []

    def tearDown(self):
        """Clean up all temp files."""
        for path in self._temp_files:
            if os.path.exists(path):
                os.unlink(path)
        for path in [self.output_path, self.error_path]:
            if os.path.exists(path):
                os.unlink(path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)

    def _create_input(self, content):
        """Helper to create a temp input file."""
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(content)
        f.close()
        self._temp_files.append(f.name)
        return f.name

    def _read_output(self):
        """Read the generated report file."""
        with open(self.output_path, "r", encoding="utf-8") as f:
            return f.read()

    def _read_errors(self):
        """Read the generated error log file."""
        with open(self.error_path, "r", encoding="utf-8") as f:
            return f.read()


class TestFullPipeline(IntegrationTestBase):
    """End-to-end tests for the full processing pipeline."""

    def test_full_pipeline(self):
        """Full pipeline processes valid and invalid records correctly."""
        input_path = self._create_input(
            "ORD001|John Smith|Laptop|1|999.99|2024-03-15\n"
            "ORD001|John Smith|Mouse|2|29.99|2024-03-15\n"
            "ORD002|Alice Brown|Monitor|1|399.99|2024-03-16\n"
            "BAD|only|three\n"
            "ORD003|Bob Wilson|Keyboard|1|79.99|2024-03-17\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        # 3 customers in report
        self.assertIn("Alice Brown", report)
        self.assertIn("Bob Wilson", report)
        self.assertIn("John Smith", report)
        self.assertIn("GRAND TOTAL", report)

        errors = self._read_errors()
        self.assertIn("Line 4:", errors)
        self.assertIn("Expected 6 fields", errors)

    def test_empty_file_produces_empty_report(self):
        """Empty input file produces report with zeroed grand total."""
        input_path = self._create_input("")
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("GRAND TOTAL", report)
        self.assertIn("$0.00", report)

        errors = self._read_errors()
        self.assertIn("No errors found.", errors)

    def test_all_malformed_records(self):
        """All malformed records produce empty report, populated error file."""
        input_path = self._create_input(
            "BAD|LINE\n"
            "ORD001|John|Laptop|-1|999.99|2024-03-15\n"
            "ORD002|Alice|Monitor|2|abc|2024-03-15\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("GRAND TOTAL", report)
        self.assertIn("$0.00", report)
        # No customer data rows
        lines = report.strip().split("\n")
        # header + sep + sep + grand total = 4 lines
        self.assertEqual(len(lines), 4)

        errors = self._read_errors()
        self.assertIn("Total errors: 3", errors)

    def test_valid_file_no_errors(self):
        """Valid file with no errors produces error file with header only."""
        input_path = self._create_input(
            "ORD001|John Smith|Laptop|1|999.99|2024-03-15\n"
        )
        run(input_path, self.output_path, self.error_path)

        errors = self._read_errors()
        self.assertIn("No errors found.", errors)
        self.assertIn("Error Log - Run:", errors)


class TestPartiallyValidOrders(IntegrationTestBase):
    """Tests for orders with a mix of valid and invalid line items."""

    def test_partially_valid_order(self):
        """Order with some valid and some malformed lines: valid processed."""
        input_path = self._create_input(
            # Valid line for ORD001
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
            # Invalid line for ORD001 (negative qty)
            "ORD001|John|Mouse|-1|29.99|2024-03-15\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("John", report)
        # John should have 1 order (ORD001 still counts)
        self.assertIn("$999.99", report)

        errors = self._read_errors()
        self.assertIn("Line 2:", errors)

    def test_order_mostly_malformed_one_valid(self):
        """Order with mostly malformed lines but one valid still counts."""
        input_path = self._create_input(
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
            "ORD001|John|Mouse|-1|29.99|2024-03-15\n"
            "ORD001|John|Keyboard|0|79.99|2024-03-15\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("John", report)
        # Only 1 valid line, order still counts

        errors = self._read_errors()
        self.assertIn("Total errors: 2", errors)

    def test_customer_all_malformed_excluded(self):
        """Customer whose ALL lines are malformed is excluded from report."""
        input_path = self._create_input(
            # Alice: all lines valid
            "ORD001|Alice|Laptop|1|999.99|2024-03-15\n"
            # Bob: all lines malformed
            "ORD002|Bob|Monitor|-1|399.99|2024-03-16\n"
            "ORD003|Bob|Keyboard|0|79.99|2024-03-17\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("Alice", report)
        self.assertNotIn("Bob", report)

        errors = self._read_errors()
        self.assertIn("Total errors: 2", errors)


class TestBlankLines(IntegrationTestBase):
    """Tests for blank line handling."""

    def test_blank_lines_skipped(self):
        """Blank lines in input are skipped silently, not logged as errors."""
        input_path = self._create_input(
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
            "\n"
            "   \n"
            "ORD002|Alice|Mouse|1|29.99|2024-03-16\n"
        )
        run(input_path, self.output_path, self.error_path)

        report = self._read_output()
        self.assertIn("John", report)
        self.assertIn("Alice", report)

        errors = self._read_errors()
        self.assertIn("No errors found.", errors)


class TestOverwriteBehavior(IntegrationTestBase):
    """Tests for file overwrite behavior."""

    def test_overwrite_second_run(self):
        """Second run completely replaces first run's output."""
        # First run with data
        input1 = self._create_input(
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
        )
        run(input1, self.output_path, self.error_path)
        report1 = self._read_output()
        self.assertIn("John", report1)

        # Second run with different data
        input2 = self._create_input(
            "ORD001|Alice|Monitor|1|399.99|2024-03-16\n"
        )
        run(input2, self.output_path, self.error_path)
        report2 = self._read_output()
        self.assertIn("Alice", report2)
        self.assertNotIn("John", report2)


class TestArgumentParsing(unittest.TestCase):
    """Tests for command line argument handling."""

    def test_missing_arguments(self):
        """Missing arguments cause SystemExit."""
        with self.assertRaises(SystemExit):
            parse_arguments([])

    def test_too_few_arguments(self):
        """Too few arguments cause SystemExit."""
        with self.assertRaises(SystemExit):
            parse_arguments(["input.txt"])

    def test_too_many_arguments(self):
        """Too many arguments cause SystemExit."""
        with self.assertRaises(SystemExit):
            parse_arguments(["a", "b", "c", "d"])

    def test_correct_arguments(self):
        """Correct number of arguments returns the three paths."""
        result = parse_arguments(["input.txt", "output.txt", "errors.txt"])
        self.assertEqual(result, ("input.txt", "output.txt", "errors.txt"))


class TestProcessInputFunction(IntegrationTestBase):
    """Tests for the process_input function specifically."""

    def test_process_input_blank_lines_not_in_errors(self):
        """Blank lines don't appear in errors list."""
        input_path = self._create_input(
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
            "\n"
            "\n"
        )
        valid_items, errors = process_input(input_path)
        self.assertEqual(len(valid_items), 1)
        self.assertEqual(len(errors), 0)

    def test_process_input_integrity_errors(self):
        """Cross-row integrity errors are captured in errors list."""
        input_path = self._create_input(
            "ORD001|John|Laptop|1|999.99|2024-03-15\n"
            "ORD001|Jane|Mouse|1|29.99|2024-03-15\n"
        )
        valid_items, errors = process_input(input_path)
        self.assertEqual(len(valid_items), 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("CustomerName", errors[0][2])


if __name__ == "__main__":
    unittest.main()

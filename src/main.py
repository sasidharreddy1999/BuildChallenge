"""
Main entry point for the order processing application.

Orchestrates the full processing pipeline as defined in Assumption 13:
1. Validate all file paths (fail fast)
2. Open input file with UTF-8 strict encoding
3. Parse and validate each line
4. Calculate line totals
5. Group valid line items by OrderID
6. Calculate order totals
7. Calculate order discounts
8. Group orders by customer
9. Aggregate customer-level summaries
10. Sort customers alphabetically
11. Calculate grand totals
12. Write formatted report to output file
13. Write error log to error file

Usage:
    python -m src.main <input_file> <output_file> <error_file>

Example:
    python -m src.main sample/orders.txt output/report.txt output/errors.txt
"""

import sys
import os
from datetime import datetime
from typing import List, Tuple

from src.file_handler import (
    validate_paths, read_input, write_report,
    write_error_log, FileValidationError
)
from src.parser import parse_line
from src.validator import IntegrityValidator
from src.calculator import (
    build_orders, calculate_order_totals_and_discounts,
    build_customer_summaries, calculate_grand_totals
)
from src.report_generator import format_report, format_error_log
from src.models import LineItem


# Expected number of command line arguments (excluding script name)
EXPECTED_ARGS = 3


def parse_arguments(args: List[str]) -> Tuple[str, str, str]:
    """
    Parse and validate command line arguments.

    Expects exactly 3 arguments: input_file, output_file, error_file.

    Args:
        args: Command line arguments (sys.argv[1:])

    Returns:
        Tuple of (input_path, output_path, error_path)

    Raises:
        SystemExit: If wrong number of arguments provided
    """
    if len(args) != EXPECTED_ARGS:
        print(
            f"Error: Expected {EXPECTED_ARGS} arguments, got {len(args)}.\n"
            f"Usage: python -m src.main <input_file> <output_file> <error_file>\n"
            f"Example: python -m src.main sample/orders.txt output/report.txt output/errors.txt"
        )
        sys.exit(1)

    return args[0], args[1], args[2]


def process_input(input_path: str) -> Tuple[List[LineItem], List[Tuple[int, str, str]]]:
    """
    Read, parse, and validate all lines from the input file.

    Corresponds to Processing Order steps 2-4. Each line goes through:
    1. Blank line check (skip silently per Assumption 2)
    2. Field-level parsing and validation (parser module)
    3. Cross-row integrity validation (validator module)

    Valid lines produce LineItem objects. Invalid lines produce error
    tuples for the error log.

    Args:
        input_path: Path to the input orders file

    Returns:
        Tuple of:
        - List of validated LineItem objects
        - List of (line_number, raw_line, error_reason) tuples
    """
    valid_items: List[LineItem] = []
    errors: List[Tuple[int, str, str]] = []
    validator = IntegrityValidator()

    for line_number, raw_line in read_input(input_path):
        # Skip blank lines silently (Assumption 2)
        if not raw_line.strip():
            continue

        # Step 3: Parse and validate fields (Assumption 12, steps 1-7)
        success, result = parse_line(raw_line, line_number)

        if not success:
            # result is the error reason string
            errors.append((line_number, raw_line, result))
            continue

        # Step 8: Cross-row integrity check (Assumption 12, step 8)
        line_item = result
        integrity_ok, integrity_error = validator.validate(line_item)

        if not integrity_ok:
            errors.append((line_number, raw_line, integrity_error))
            continue

        # Line passed all validation — add to valid items
        valid_items.append(line_item)

    return valid_items, errors


def run(input_path: str, output_path: str, error_path: str) -> None:
    """
    Execute the full order processing pipeline.

    Follows all 13 steps of the Processing Order (Assumption 13).
    This function is separated from main() to allow direct invocation
    in integration tests without going through command line parsing.

    Args:
        input_path: Path to the input orders file
        output_path: Path for the output report file
        error_path: Path for the error log file

    Raises:
        FileValidationError: If any file path validation fails
    """
    # Step 1: Validate all file paths (fail fast)
    validate_paths(input_path, output_path, error_path)

    # Steps 2-4: Read, parse, validate, and calculate line totals
    valid_items, errors = process_input(input_path)

    # Step 5: Group valid line items by OrderID
    orders = build_orders(valid_items)

    # Steps 6-7: Calculate order totals and discounts
    calculate_order_totals_and_discounts(orders)

    # Steps 8-10: Group by customer, aggregate summaries, sort alphabetically
    summaries = build_customer_summaries(orders)

    # Step 11: Calculate grand totals
    grand_total = calculate_grand_totals(summaries)

    # Step 12: Write formatted report to output file
    report_content = format_report(summaries, grand_total)
    write_report(output_path, report_content)

    # Step 13: Write error log to error file
    # Generate timestamp for the error log header (Assumption 10)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    input_filename = os.path.basename(input_path)
    error_content = format_error_log(input_filename, timestamp, errors)
    write_error_log(error_path, error_content)

    # Print summary to console
    print(f"Processing complete.")
    print(f"  Input file:  {input_path}")
    print(f"  Valid items: {len(valid_items)}")
    print(f"  Errors:      {len(errors)}")
    print(f"  Customers:   {len(summaries)}")
    print(f"  Orders:      {grand_total.num_orders}")
    print(f"  Report:      {output_path}")
    print(f"  Error log:   {error_path}")


def main() -> None:
    """
    Main entry point. Parses arguments and runs the pipeline.

    All errors are caught at this level and printed as user-friendly
    messages with a non-zero exit code, rather than raw stack traces.
    """
    # Parse command line arguments
    input_path, output_path, error_path = parse_arguments(sys.argv[1:])

    try:
        run(input_path, output_path, error_path)
    except FileValidationError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()

"""
Report generator module for the order processing application.

Handles formatted report output as defined in Assumptions 8 and 9:
- Customer summary rows with: name, num_orders, total_items,
  gross_total, discount, net_total
- Dynamic column widths based on longest value per column
- Currency formatting with $ prefix and 2 decimal places
- Grand total row at the bottom summing all numeric columns
- Customer name left-aligned, numeric columns right-aligned

Also handles error file formatting as defined in Assumption 10:
- Header line with run timestamp and input filename
- Each error entry: line number + raw line + reason
"""

from decimal import Decimal
from typing import List, Tuple

from src.models import CustomerSummary


# Column headers for the report
HEADERS = [
    "Customer Name",
    "Orders",
    "Total Items",
    "Gross Total",
    "Discount",
    "Net Total"
]


def _format_currency(value: Decimal) -> str:
    """
    Format a Decimal value as currency with $ prefix and 2 decimal places.

    Examples:
        Decimal('1999.98') -> '$1999.98'
        Decimal('0.00')    -> '$0.00'
        Decimal('50.10')   -> '$50.10'

    Args:
        value: Decimal monetary value

    Returns:
        String formatted as '$X.XX'
    """
    return f"${value:.2f}"


def _format_items(value: Decimal) -> str:
    """
    Format total items with clean decimal display, trailing zeros dropped.

    Per Assumption 8: total items displayed as clean decimal.
    Integer quantities display as integers (no '.0'), decimal
    quantities keep their meaningful decimals.

    Examples:
        Decimal('7')   -> '7'
        Decimal('7.0') -> '7'
        Decimal('7.5') -> '7.5'
        Decimal('2.50') -> '2.5'

    Args:
        value: Decimal quantity value

    Returns:
        String with trailing zeros removed
    """
    # Normalize removes trailing zeros, but converts '0.00' to '0'
    # which is fine for item counts
    normalized = value.normalize()

    # Handle edge case where normalize converts to scientific notation
    # for very small or very large numbers (e.g., Decimal('1E+2') for 100)
    if "E" in str(normalized):
        return str(value.quantize(Decimal("1")))

    return str(normalized)


def _build_row_values(summary: CustomerSummary) -> List[str]:
    """
    Convert a CustomerSummary into a list of formatted string values.

    Applies the formatting rules from Assumption 8:
    - Customer name: as-is
    - Number of orders: plain integer
    - Total items: clean decimal, trailing zeros dropped
    - Gross total, discount, net total: $ prefix, 2 decimal places

    Args:
        summary: CustomerSummary to format

    Returns:
        List of 6 formatted string values
    """
    return [
        summary.customer_name,
        str(summary.num_orders),
        _format_items(summary.total_items),
        _format_currency(summary.gross_total),
        _format_currency(summary.discount),
        _format_currency(summary.net_total)
    ]


def _calculate_column_widths(
    headers: List[str],
    data_rows: List[List[str]],
    grand_total_row: List[str]
) -> List[int]:
    """
    Calculate dynamic column widths based on the longest value in each column.

    Considers headers, all data rows, and the grand total row to ensure
    every value fits without truncation (Assumption 9).

    Args:
        headers: List of column header strings
        data_rows: List of rows, each a list of formatted string values
        grand_total_row: Grand total row as list of formatted string values

    Returns:
        List of integer widths, one per column
    """
    num_cols = len(headers)
    widths = [len(h) for h in headers]

    # Check each data row
    for row in data_rows:
        for i in range(num_cols):
            widths[i] = max(widths[i], len(row[i]))

    # Check grand total row
    for i in range(num_cols):
        widths[i] = max(widths[i], len(grand_total_row[i]))

    return widths


def _format_row(values: List[str], widths: List[int]) -> str:
    """
    Format a single row with proper alignment and spacing.

    First column (customer name) is left-aligned per Assumption 8.
    All other columns (numeric) are right-aligned for readability.
    Columns are separated by '  ' (two spaces) for clarity.

    Args:
        values: List of formatted string values for this row
        widths: List of column widths

    Returns:
        Formatted row string
    """
    parts = []
    for i, (val, width) in enumerate(zip(values, widths)):
        if i == 0:
            # Customer name: left-aligned
            parts.append(val.ljust(width))
        else:
            # Numeric columns: right-aligned
            parts.append(val.rjust(width))

    return "  ".join(parts)


def _format_separator(widths: List[int]) -> str:
    """
    Create a separator line of dashes matching column widths.

    Args:
        widths: List of column widths

    Returns:
        Separator string (e.g., '----------  ------  ...')
    """
    return "  ".join("-" * w for w in widths)


def format_report(
    summaries: List[CustomerSummary],
    grand_total: CustomerSummary
) -> str:
    """
    Generate the complete formatted summary report.

    Produces a table with:
    - Header row with column names
    - Separator line
    - One data row per customer (sorted alphabetically by caller)
    - Separator line
    - Grand total row summing all numeric columns

    Column widths are dynamic, calculated from the longest value
    in each column including headers and grand total (Assumption 9).

    Args:
        summaries: List of CustomerSummary objects (pre-sorted alphabetically)
        grand_total: CustomerSummary with aggregated grand totals

    Returns:
        Complete formatted report as a string ready to write to file.
        Returns a header-only report if summaries list is empty.
    """
    # Convert all summaries to formatted string rows
    data_rows = [_build_row_values(s) for s in summaries]
    grand_total_row = _build_row_values(grand_total)

    # Calculate dynamic column widths
    widths = _calculate_column_widths(HEADERS, data_rows, grand_total_row)

    # Build the report
    lines = []

    # Header row
    lines.append(_format_row(HEADERS, widths))

    # Separator after header
    lines.append(_format_separator(widths))

    # Data rows (one per customer)
    for row in data_rows:
        lines.append(_format_row(row, widths))

    # Separator before grand total
    lines.append(_format_separator(widths))

    # Grand total row
    lines.append(_format_row(grand_total_row, widths))

    # Join with newlines and add trailing newline
    return "\n".join(lines) + "\n"


def format_error_log(
    input_filename: str,
    timestamp: str,
    errors: List[Tuple[int, str, str]]
) -> str:
    """
    Generate the formatted error log content.

    Per Assumption 10:
    - Header line with run timestamp and input filename
    - Each error: line number + raw line + reason
    - Created even if no errors (header only)

    Args:
        input_filename: Name of the input file being processed
        timestamp: ISO format timestamp string for the run
        errors: List of (line_number, raw_line, reason) tuples

    Returns:
        Complete error log content as a string ready to write to file
    """
    lines = []

    # Header line with timestamp and input filename
    lines.append(f"Error Log - Run: {timestamp} - Input: {input_filename}")
    lines.append("")  # Blank line after header

    if not errors:
        lines.append("No errors found.")
    else:
        lines.append(f"Total errors: {len(errors)}")
        lines.append("")  # Blank line before error entries

        for line_number, raw_line, reason in errors:
            lines.append(f"Line {line_number}: {raw_line}")
            lines.append(f"  Error: {reason}")
            lines.append("")  # Blank line between entries

    return "\n".join(lines) + "\n"

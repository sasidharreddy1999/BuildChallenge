"""
Parser module for the order processing application.

Handles line-level parsing and field validation. Each line from the input
file is processed through a strict validation pipeline (Assumption 12):
1. Split by pipe delimiter
2. Check exactly 6 fields
3. Trim all fields
4. Check no field is empty
5. Validate Quantity (regex, Decimal, > 0)
6. Validate UnitPrice (regex, Decimal, >= 0)
7. Validate OrderDate (regex, calendar validity)
8. Calculate line_total

Cross-row integrity checks (step 8 in Assumption 12) are handled
separately by the validator module.
"""

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from datetime import date
from typing import Tuple, Union

from src.models import LineItem


# Regex for valid numeric format: standard decimal numbers only
# Accepts: "123", "123.45", "0.5", "0"
# Rejects: scientific notation ("1e2"), hex ("0xFF"), negative ("-1"),
#          currency symbols ("$9.99"), comma decimals ("9,99")
NUMERIC_REGEX = re.compile(r"^\d+(\.\d+)?$")

# Regex for valid date format: strictly YYYY-MM-DD with 4-2-2 digits
# Rejects: "2024-3-5", "03/15/2024", "2024-03-15T00:00:00"
DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Number of expected fields per record
EXPECTED_FIELD_COUNT = 6

# Precision for rounding monetary values to 2 decimal places
TWO_PLACES = Decimal("0.01")


def parse_line(line: str, line_number: int) -> Tuple[bool, Union[LineItem, str]]:
    """
    Parse and validate a single line from the input file.

    Follows the validation order defined in Assumption 12. Returns either
    a valid LineItem or an error reason string.

    Args:
        line: Raw line string from the input file
        line_number: 1-based line number for error reporting

    Returns:
        Tuple of (success: bool, result: LineItem or error_reason: str)
        - (True, LineItem) if parsing and validation succeed
        - (False, str) if any validation step fails
    """
    # Step 1: Split by pipe delimiter
    fields = line.split("|")

    # Step 2: Check exactly 6 fields
    if len(fields) != EXPECTED_FIELD_COUNT:
        return (False, f"Expected {EXPECTED_FIELD_COUNT} fields, found {len(fields)}")

    # Step 3: Trim all fields
    fields = [f.strip() for f in fields]

    # Step 4: Check no field is empty
    field_names = ["OrderID", "CustomerName", "ProductName",
                   "Quantity", "UnitPrice", "OrderDate"]
    for i, (name, value) in enumerate(zip(field_names, fields)):
        if not value:
            return (False, f"Empty {name} field")

    # Unpack trimmed fields
    order_id, customer_name, product_name, qty_str, price_str, date_str = fields

    # Step 5: Validate Quantity
    quantity, error = _validate_quantity(qty_str)
    if error:
        return (False, error)

    # Step 6: Validate UnitPrice
    unit_price, error = _validate_unit_price(price_str)
    if error:
        return (False, error)

    # Step 7: Validate OrderDate
    order_date, error = _validate_date(date_str)
    if error:
        return (False, error)

    # Calculate line_total: round(quantity * unit_price, 2 decimal places)
    # Uses banker's rounding (round half to even) per Assumption 7
    line_total = (quantity * unit_price).quantize(TWO_PLACES, rounding=ROUND_HALF_EVEN)

    # All validations passed — construct LineItem
    line_item = LineItem(
        order_id=order_id,
        customer_name=customer_name,
        product_name=product_name,
        quantity=quantity,
        unit_price=unit_price,
        order_date=order_date,
        line_total=line_total
    )

    return (True, line_item)


def _validate_quantity(qty_str: str) -> Tuple[Union[Decimal, None], Union[None, str]]:
    """
    Validate the Quantity field per Assumption 4.

    Must match numeric regex (no scientific notation, hex, etc.),
    parse as Decimal, and be strictly greater than 0.

    Args:
        qty_str: Trimmed quantity string from the input

    Returns:
        Tuple of (Decimal value or None, error message or None)
    """
    # Step 5a: Regex match
    if not NUMERIC_REGEX.match(qty_str):
        return (None, f"Quantity '{qty_str}' is not a valid number")

    # Step 5b: Parse as Decimal
    try:
        quantity = Decimal(qty_str)
    except InvalidOperation:
        return (None, f"Quantity '{qty_str}' could not be parsed as Decimal")

    # Step 5c: Must be > 0
    if quantity <= 0:
        return (None, f"Quantity must be positive, got {qty_str}")

    return (quantity, None)


def _validate_unit_price(price_str: str) -> Tuple[Union[Decimal, None], Union[None, str]]:
    """
    Validate the UnitPrice field per Assumption 4.

    Must match numeric regex (no scientific notation, currency symbols, etc.),
    parse as Decimal, and be non-negative (>= 0, since free items are allowed).

    Args:
        price_str: Trimmed unit price string from the input

    Returns:
        Tuple of (Decimal value or None, error message or None)
    """
    # Step 6a: Regex match
    if not NUMERIC_REGEX.match(price_str):
        return (None, f"UnitPrice '{price_str}' is not a valid number")

    # Step 6b: Parse as Decimal
    try:
        unit_price = Decimal(price_str)
    except InvalidOperation:
        return (None, f"UnitPrice '{price_str}' could not be parsed as Decimal")

    # Step 6c: Must be >= 0 (zero allowed for free items)
    if unit_price < 0:
        return (None, f"UnitPrice must be non-negative, got {price_str}")

    return (unit_price, None)


def _validate_date(date_str: str) -> Tuple[Union[date, None], Union[None, str]]:
    """
    Validate the OrderDate field per Assumption 4.

    Two-step validation:
    1. Regex ensures strict YYYY-MM-DD format (catches wrong separators,
       wrong digit counts, appended timestamps)
    2. Calendar validation ensures the date actually exists
       (catches Feb 30, Month 13, etc.)

    Any date range is allowed (past or future) per our assumptions.

    Args:
        date_str: Trimmed date string from the input

    Returns:
        Tuple of (date value or None, error message or None)
    """
    # Step 7a: Regex match for strict YYYY-MM-DD format
    if not DATE_REGEX.match(date_str):
        return (None, f"OrderDate '{date_str}' does not match YYYY-MM-DD format")

    # Step 7b: Parse and validate as a real calendar date
    try:
        year, month, day = date_str.split("-")
        order_date = date(int(year), int(month), int(day))
    except ValueError as e:
        return (None, f"OrderDate '{date_str}' is not a valid calendar date: {e}")

    return (order_date, None)

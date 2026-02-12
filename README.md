# Order Processing Application

A Python command-line application that reads pipe-delimited order data, validates records, calculates discounts, and generates formatted customer summary reports.

## Setup & Installation

### Prerequisites

- Python 3.8 or higher

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd order_processor

# Install dependencies
pip install -r requirements.txt
```

The application itself uses only Python standard library modules (`decimal`, `datetime`, `dataclasses`, `re`, `os`, `sys`). The only external dependency is `pytest` for running the test suite.

## How to Run the Application

```bash
python -m src.main <input_file> <output_file> <error_file>
```

### Example

```bash
python -m src.main sample/orders.txt output/report.txt output/errors.txt
```

### Arguments

| Argument | Description |
|---|---|
| `input_file` | Path to the pipe-delimited input orders file |
| `output_file` | Path where the customer summary report will be written |
| `error_file` | Path where the error log will be written |

All three arguments are required. The output and error files are overwritten each run.

## How to Run the Tests

```bash
# Run all tests with verbose output
python -m pytest tests/ -v

# Run a specific test file
python -m pytest tests/test_parser.py -v

# Run with short summary
python -m pytest tests/
```

The test suite contains 110 tests across 6 test files covering all validation rules, business logic, formatting, file I/O, and end-to-end integration scenarios.

| Test File | Tests | Coverage Area |
|---|---|---|
| `test_parser.py` | 28 | Field-level parsing and validation |
| `test_validator.py` | 10 | Cross-row integrity checks |
| `test_calculator.py` | 21 | Business logic, grouping, discounts |
| `test_report_generator.py` | 14 | Report and error log formatting |
| `test_file_handler.py` | 14 | File I/O and path validation |
| `test_integration.py` | 13 | End-to-end pipeline scenarios |

## Input File Format

Pipe-delimited text file with no header row. Each line represents a line item within an order.

```
OrderID|CustomerName|ProductName|Quantity|UnitPrice|OrderDate
```

### Field Definitions

| Field | Type | Rules |
|---|---|---|
| OrderID | String | Non-empty after trimming |
| CustomerName | String | Non-empty after trimming |
| ProductName | String | Non-empty after trimming |
| Quantity | Decimal | Positive (> 0), format: `^\d+(\.\d+)?$` |
| UnitPrice | Decimal | Non-negative (≥ 0), format: `^\d+(\.\d+)?$` |
| OrderDate | Date | Format: `YYYY-MM-DD`, must be a valid calendar date |

## Sample Input

```
ORD001|Alice Johnson|Laptop|1|799.99|2024-03-15
ORD001|Alice Johnson|Laptop Bag|1|49.99|2024-03-15
ORD001|Alice Johnson|USB Mouse|2|24.99|2024-03-15
ORD002|Bob Martinez|Office Chair|1|459.99|2024-03-16
ORD003|Bob Martinez|Desk Lamp|3|33.33|2024-03-17
ORD004|Carol Chen|Server Rack|1|1299.00|2024-03-18
ORD004|Carol Chen|Network Cable|10|12.50|2024-03-18
ORD004|Carol Chen|Cable Ties|1|0|2024-03-18
ORD005|Diana Patel|Keyboard|1|250.00|2024-03-19
ORD005|Diana Patel|Monitor Stand|1|250.00|2024-03-19
ORD006|Edward Kim|Webcam|1|89.99|2024-03-20
ORD007|Alice Johnson|Printer Paper|2.5|40.00|2024-03-21
ORD008|Bob Martinez|Whiteboard|1|199.99|2024-03-22
ORD008|Bob Martinez|Markers Set|4|12.50|2024-03-22
ORD009|Carol Chen|Backup Drive|2|175.00|2024-03-23
ORD010|Diana Patel|Headphones|1|349.99|2024-03-24
ORD011|Edward Kim|Monitor|1|599.99|2024-03-25
ORD011|Edward Kim|Monitor Arm|1|79.99|2024-03-25
ORD012|Alice Johnson|Docking Station|1|189.99|2024-03-26
ORD013|Fiona Garcia|Standing Desk|1|549.99|2024-03-27
ORD013|Fiona Garcia|Anti-Fatigue Mat|1|39.99|2024-03-27
ORD014|Fiona Garcia|Desk Organizer|2|24.99|2024-03-28
ORD015|Bob Martinez|Ergonomic Mouse|1|69.99|2024-03-29
ORD016|Carol Chen|UPS Battery|1|399.99|2024-03-30

ORD017|Edward Kim|Speakers|1|149.99|2024-04-01
BAD_RECORD_MISSING_FIELDS|only|three
ORD018|Alice Johnson|Tablet|-1|499.99|2024-04-02
ORD019|Bob Martinez|Stapler|0|15.99|2024-04-03
ORD020|Carol Chen|Paper|5|abc|2024-04-04
ORD021|Diana Patel|Binder|1|$12.99|2024-04-05
ORD022|Edward Kim|Pen Set|1|9.99|2024-13-01
ORD023|Fiona Garcia|Notebook|2|7,99|2024-04-07
ORD024|Alice Johnson|Charger|1|29.99|2024-02-30
ORD025|Bob Martinez|Ruler|1|5.99|2024-04-09T10:30:00
ORD026|Carol Chen|Tape|1e2|3.99|2024-04-10
ORD027||Scissors|1|8.99|2024-04-11
ORD004|Carol Chen|Network Cable|5|12.50|2024-03-18
ORD004|Wrong Person|Patch Panel|1|89.99|2024-03-18
ORD004|Carol Chen|Fiber Optic Cable|1|45.00|2024-04-15
```

This sample includes:
- 17 valid orders across 6 customers
- Multi-line item orders (ORD001 has 3 products, ORD004 has 3 products)
- One free item (Cable Ties at $0.00)
- One decimal quantity (Printer Paper × 2.5)
- One order totaling exactly $500.00 (ORD005 — no discount)
- Mix of orders above and below the $500 discount threshold
- 14 intentionally malformed records covering every error type
- Cross-row integrity violations (duplicate product, conflicting customer, conflicting date)

## Sample Output — Customer Summary Report

```
Customer Name  Orders  Total Items  Gross Total  Discount  Net Total
-------------  ------  -----------  -----------  --------  ---------
Alice Johnson       3          7.5     $1189.95    $90.00   $1099.95
Bob Martinez        4           10      $879.96     $0.00    $879.96
Carol Chen          3           15     $2173.99   $142.40   $2031.59
Diana Patel         2            3      $849.99     $0.00    $849.99
Edward Kim          3            4      $919.96    $68.00    $851.96
Fiona Garcia        2            4      $639.96    $59.00    $580.96
-------------  ------  -----------  -----------  --------  ---------
GRAND TOTAL        17         43.5     $6653.81   $359.40   $6294.41
```

## Sample Output — Error Log

```
Error Log - Run: 2026-02-12 07:37:47 - Input: orders.txt

Total errors: 14

Line 27: BAD_RECORD_MISSING_FIELDS|only|three
  Error: Expected 6 fields, found 3

Line 28: ORD018|Alice Johnson|Tablet|-1|499.99|2024-04-02
  Error: Quantity '-1' is not a valid number

Line 29: ORD019|Bob Martinez|Stapler|0|15.99|2024-04-03
  Error: Quantity must be positive, got 0

Line 30: ORD020|Carol Chen|Paper|5|abc|2024-04-04
  Error: UnitPrice 'abc' is not a valid number

Line 31: ORD021|Diana Patel|Binder|1|$12.99|2024-04-05
  Error: UnitPrice '$12.99' is not a valid number

Line 32: ORD022|Edward Kim|Pen Set|1|9.99|2024-13-01
  Error: OrderDate '2024-13-01' is not a valid calendar date: month must be in 1..12

Line 33: ORD023|Fiona Garcia|Notebook|2|7,99|2024-04-07
  Error: UnitPrice '7,99' is not a valid number

Line 34: ORD024|Alice Johnson|Charger|1|29.99|2024-02-30
  Error: OrderDate '2024-02-30' is not a valid calendar date: day is out of range for month

Line 35: ORD025|Bob Martinez|Ruler|1|5.99|2024-04-09T10:30:00
  Error: OrderDate '2024-04-09T10:30:00' does not match YYYY-MM-DD format

Line 36: ORD026|Carol Chen|Tape|1e2|3.99|2024-04-10
  Error: Quantity '1e2' is not a valid number

Line 37: ORD027||Scissors|1|8.99|2024-04-11
  Error: Empty CustomerName field

Line 38: ORD004|Carol Chen|Network Cable|5|12.50|2024-03-18
  Error: Duplicate product 'Network Cable' for OrderID 'ORD004'

Line 39: ORD004|Wrong Person|Patch Panel|1|89.99|2024-03-18
  Error: CustomerName 'Wrong Person' conflicts with existing 'Carol Chen' for OrderID 'ORD004'

Line 40: ORD004|Carol Chen|Fiber Optic Cable|1|45.00|2024-04-15
  Error: OrderDate '2024-04-15' conflicts with existing '2024-03-18' for OrderID 'ORD004'
```

## Project Structure

```
order_processor/
├── src/
│   ├── __init__.py
│   ├── __main__.py          # Entry point for python -m src.main
│   ├── main.py              # CLI parsing and pipeline orchestration
│   ├── models.py            # Data classes (LineItem, Order, CustomerSummary)
│   ├── parser.py            # Line parsing and field validation
│   ├── validator.py         # Cross-row integrity checks
│   ├── calculator.py        # Business logic (totals, discounts, summaries)
│   ├── report_generator.py  # Report and error log formatting
│   └── file_handler.py      # File I/O and path validation
├── tests/
│   ├── __init__.py
│   ├── test_parser.py           # 28 tests — field parsing
│   ├── test_validator.py        # 10 tests — cross-row integrity
│   ├── test_calculator.py       # 21 tests — business logic
│   ├── test_report_generator.py # 14 tests — output formatting
│   ├── test_file_handler.py     # 14 tests — file I/O
│   └── test_integration.py      # 13 tests — end-to-end
├── sample/
│   └── orders.txt           # Sample input file
├── output/                  # Generated output (created at runtime)
│   ├── report.txt
│   └── errors.txt
├── requirements.txt
└── README.md
```

## Assumptions

### 1. Data Model
- Each row in the input file is a line item within an order.
- Multiple rows can share the same OrderID (one order, multiple products).
- The OrderID + ProductName combination is unique.
- The same OrderID must have the same CustomerName and OrderDate across all its line items.
- Cross-row conflicts are resolved by first-write-wins — later conflicting lines are rejected.
- Partially valid orders are allowed — malformed lines are logged, valid lines are processed.
- An OrderID counts as an order if it has at least one valid line item.

### 2. File Handling
- Input file is UTF-8 encoded with strict mode (non-UTF-8 bytes cause a graceful error and exit).
- No header row — the first line is data.
- One record per line, newline-delimited.
- Blank lines are skipped silently (not logged as errors).
- Fields cannot contain pipe characters (pipe is the sole delimiter, no escaping).
- File paths are provided as command line arguments.
- All file paths are validated before processing begins (fail fast).
- Input file must exist and be readable; output and error files must be writable.
- Output and error files are overwritten each run.
- An empty input file produces an empty report (not an error).

### 3. Row-Level Validation
- Each row must have exactly 6 pipe-delimited fields.
- Leading/trailing whitespace is trimmed on all fields after splitting.
- All fields must be non-empty after trimming.
- Both parse errors and business-rule violations are treated as malformed.
- Cross-row integrity conflicts are also treated as malformed.

### 4. Field Validation

| Field | Type | Valid | Invalid |
|---|---|---|---|
| OrderID | String | Non-empty after trim | Empty or missing |
| CustomerName | String | Non-empty after trim | Empty or missing |
| ProductName | String | Non-empty after trim | Empty or missing |
| Quantity | Decimal | Positive (> 0), regex `^\d+(\.\d+)?$` | Zero, negative, non-numeric, scientific notation, hex |
| UnitPrice | Decimal | Non-negative (≥ 0), regex `^\d+(\.\d+)?$` | Negative, non-numeric, scientific notation, currency symbols, comma decimals |
| OrderDate | Date | Regex `^\d{4}-\d{2}-\d{2}$` AND valid calendar date | Wrong format, invalid date, timestamps |

### 5. Cross-Row Integrity
- Same OrderID must have the same CustomerName as the first occurrence; otherwise the later line is rejected.
- Same OrderID must have the same OrderDate as the first occurrence; otherwise the later line is rejected.
- OrderID + ProductName combination must be unique; duplicates are rejected.

### 6. Customer Matching and Sorting
- Exact match, case-sensitive, no normalization ("John Smith" ≠ "john smith").
- Report is sorted alphabetically by customer name.
- Customers with zero valid line items are excluded from the report.

### 7. Business Logic — Calculations
- All monetary arithmetic uses Python's `Decimal` module.
- Line total = `round(quantity × unit_price, 2 decimal places)`.
- Order total = sum of rounded line totals for that OrderID.
- If order total > $500.00 (strictly greater): discount = `round(order_total × 0.10, 2 decimal places)`.
- If order total ≤ $500.00: no discount (`Decimal('0.00')`).
- Gross total per customer = sum of order totals.
- Discount per customer = sum of order-level discounts.
- Net total per customer = gross total − discount.
- Rounding uses banker's rounding (round half to even) via `Decimal.quantize`.
- No upper bounds on quantity or price.

### 8. Report Format
- Dynamic column widths based on the longest value per column (including header and grand total).
- Customer name is left-aligned; numeric columns are right-aligned.
- Monetary columns use `$` prefix with exactly 2 decimal places.
- Total items uses clean decimal display (trailing zeros dropped).
- Number of orders is displayed as a plain integer.
- Grand total row at the bottom sums all numeric columns.
- Grand total row is labeled "GRAND TOTAL" in the customer name column.

### 9. Error File
- Header line with run timestamp and input filename.
- Each error entry contains: line number, raw line content, and reason for rejection.
- Overwritten each run.
- If no errors, the error file is still created with a header and "No errors found."

### 10. Validation Order (per line)
1. Split by pipe delimiter
2. Check exactly 6 fields
3. Trim all fields
4. Check no field is empty
5. Validate Quantity (regex → parse → > 0)
6. Validate UnitPrice (regex → parse → ≥ 0)
7. Validate OrderDate (regex → calendar validity)
8. Cross-row integrity (CustomerName match → OrderDate match → unique product)
9. Accept line item

### 11. Processing Order
1. Validate all file paths (fail fast)
2. Open input file with UTF-8 strict encoding
3. Parse and validate each line
4. Calculate line totals
5. Group valid line items by OrderID
6. Calculate order totals (sum of line totals per order)
7. Calculate order discounts
8. Group orders by customer
9. Aggregate customer-level summaries
10. Sort customers alphabetically
11. Calculate grand totals
12. Write formatted report to output file
13. Write error log to error file

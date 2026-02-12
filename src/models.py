"""
Data models for the order processing application.

Defines three core dataclasses that represent the data at different
levels of aggregation:
- LineItem: A single parsed line from the input file (one product in an order)
- Order: A group of line items sharing the same OrderID
- CustomerSummary: Aggregated totals for a single customer across all their orders
"""

from dataclasses import dataclass, field
from decimal import Decimal
from datetime import date
from typing import List


@dataclass
class LineItem:
    """
    Represents a single line item parsed from the input file.

    Each row in the input file becomes one LineItem. Multiple LineItems
    can belong to the same order (sharing an OrderID).

    Attributes:
        order_id: Unique identifier for the order (e.g., 'ORD001')
        customer_name: Name of the customer who placed the order
        product_name: Name of the product ordered
        quantity: Number of units ordered (positive Decimal, > 0)
        unit_price: Price per unit (non-negative Decimal, >= 0 for free items)
        order_date: Date the order was placed
        line_total: Calculated as round(quantity * unit_price, 2 decimal places)
    """
    order_id: str
    customer_name: str
    product_name: str
    quantity: Decimal
    unit_price: Decimal
    order_date: date
    line_total: Decimal


@dataclass
class Order:
    """
    Represents a complete order, grouping all line items under one OrderID.

    An order may contain multiple products (line items). The discount is
    calculated at the order level: if order_total > $500, a 10% discount
    is applied.

    Attributes:
        order_id: Unique identifier for this order
        customer_name: Name of the customer (same across all line items)
        order_date: Date of the order (same across all line items)
        line_items: List of LineItem objects belonging to this order
        order_total: Sum of all line item totals (calculated after grouping)
        discount: 10% of order_total if order_total > $500, else $0.00
    """
    order_id: str
    customer_name: str
    order_date: date
    line_items: List[LineItem] = field(default_factory=list)
    order_total: Decimal = Decimal("0.00")
    discount: Decimal = Decimal("0.00")


@dataclass
class CustomerSummary:
    """
    Aggregated summary for a single customer across all their orders.

    Used to generate the final report. Also used for the grand total row
    where customer_name is set to "GRAND TOTAL".

    Attributes:
        customer_name: Name of the customer, or "GRAND TOTAL" for the summary row
        num_orders: Count of unique OrderIDs for this customer
        total_items: Sum of quantities across all line items
        gross_total: Sum of order totals before any discounts
        discount: Sum of order-level discounts
        net_total: gross_total - discount
    """
    customer_name: str
    num_orders: int
    total_items: Decimal
    gross_total: Decimal
    discount: Decimal
    net_total: Decimal

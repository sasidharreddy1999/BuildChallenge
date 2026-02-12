"""
Calculator module for the order processing application.

Handles all business logic calculations as defined in Assumption 7
and Processing Order steps 5-11 (Assumption 13):
- Step 5: Group valid line items by OrderID into Order objects
- Step 6: Calculate order totals (sum of rounded line totals)
- Step 7: Calculate order discounts (10% if order total > $500)
- Step 8: Group orders by customer
- Step 9: Aggregate customer-level summaries
- Step 10: Sort customers alphabetically
- Step 11: Calculate grand totals across all customers

All monetary arithmetic uses Python's Decimal module with banker's
rounding (round half to even) to avoid floating point errors.
"""

from collections import OrderedDict
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Dict, List

from src.models import LineItem, Order, CustomerSummary


# Discount threshold: orders with totals strictly greater than this get 10% off
DISCOUNT_THRESHOLD = Decimal("500")

# Discount rate: 10%
DISCOUNT_RATE = Decimal("0.10")

# Precision for rounding monetary values to 2 decimal places
TWO_PLACES = Decimal("0.01")


def build_orders(line_items: List[LineItem]) -> List[Order]:
    """
    Group validated line items by OrderID into Order objects.

    Corresponds to Processing Order step 5. Each unique OrderID
    becomes one Order containing all its line items. The customer_name
    and order_date are taken from the first line item (cross-row
    integrity has already been validated, so all items in an order
    share the same customer and date).

    Args:
        line_items: List of validated LineItem objects

    Returns:
        List of Order objects, one per unique OrderID,
        in the order they were first encountered in the file
    """
    # Use OrderedDict to preserve insertion order (first occurrence order)
    orders_by_id: Dict[str, Order] = OrderedDict()

    for item in line_items:
        if item.order_id not in orders_by_id:
            # Create a new Order from the first line item seen for this OrderID
            orders_by_id[item.order_id] = Order(
                order_id=item.order_id,
                customer_name=item.customer_name,
                order_date=item.order_date
            )
        orders_by_id[item.order_id].line_items.append(item)

    return list(orders_by_id.values())


def calculate_order_totals_and_discounts(orders: List[Order]) -> List[Order]:
    """
    Calculate order total and discount for each order.

    Corresponds to Processing Order steps 6-7.
    - Order total = sum of all rounded line totals in the order
    - If order total > $500: discount = round(order_total * 0.10, 2)
    - If order total <= $500: discount = $0.00

    Discount is calculated once at the order level and rounded once,
    not per line item, to avoid penny mismatches (Assumption 7).

    Args:
        orders: List of Order objects with line_items populated

    Returns:
        The same list of Order objects with order_total and discount set
    """
    for order in orders:
        # Step 6: Sum rounded line totals (line_total is already rounded to 2dp)
        order.order_total = sum(
            item.line_total for item in order.line_items
        )

        # Step 7: Apply discount if order total exceeds threshold
        if order.order_total > DISCOUNT_THRESHOLD:
            order.discount = (order.order_total * DISCOUNT_RATE).quantize(
                TWO_PLACES, rounding=ROUND_HALF_EVEN
            )
        else:
            order.discount = Decimal("0.00")

    return orders


def build_customer_summaries(orders: List[Order]) -> List[CustomerSummary]:
    """
    Aggregate orders into customer-level summaries, sorted alphabetically.

    Corresponds to Processing Order steps 8-10.
    Per customer, calculates:
    - Number of orders: count of unique OrderIDs
    - Total items purchased: sum of quantities across all line items
    - Gross total: sum of order totals (before discount)
    - Discount: sum of order-level discounts
    - Net total: gross total - discount

    Customer matching is exact, case-sensitive (Assumption 6).
    Results are sorted alphabetically by customer name (Assumption 7).

    Args:
        orders: List of Order objects with totals and discounts calculated

    Returns:
        List of CustomerSummary objects sorted alphabetically by customer name
    """
    # Group orders by customer name
    customer_orders: Dict[str, List[Order]] = {}
    for order in orders:
        customer_name = order.customer_name
        if customer_name not in customer_orders:
            customer_orders[customer_name] = []
        customer_orders[customer_name].append(order)

    # Build summary for each customer
    summaries = []
    for customer_name, cust_orders in customer_orders.items():
        # Number of orders = count of unique OrderIDs
        num_orders = len(cust_orders)

        # Total items = sum of quantities across all line items in all orders
        total_items = sum(
            item.quantity
            for order in cust_orders
            for item in order.line_items
        )

        # Gross total = sum of order totals before discount
        gross_total = sum(order.order_total for order in cust_orders)

        # Discount = sum of order-level discounts
        discount = sum(order.discount for order in cust_orders)

        # Net total = gross total - discount
        net_total = gross_total - discount

        summaries.append(CustomerSummary(
            customer_name=customer_name,
            num_orders=num_orders,
            total_items=total_items,
            gross_total=gross_total,
            discount=discount,
            net_total=net_total
        ))

    # Step 10: Sort alphabetically by customer name
    summaries.sort(key=lambda s: s.customer_name)

    return summaries


def calculate_grand_totals(summaries: List[CustomerSummary]) -> CustomerSummary:
    """
    Calculate the grand total row by summing all customer summaries.

    Corresponds to Processing Order step 11. Sums all numeric columns
    across all customers (Assumption 9).

    Args:
        summaries: List of CustomerSummary objects

    Returns:
        A CustomerSummary with customer_name="GRAND TOTAL" and all
        numeric fields summed. Returns a zeroed-out grand total if
        the summaries list is empty.
    """
    if not summaries:
        return CustomerSummary(
            customer_name="GRAND TOTAL",
            num_orders=0,
            total_items=Decimal("0"),
            gross_total=Decimal("0.00"),
            discount=Decimal("0.00"),
            net_total=Decimal("0.00")
        )

    return CustomerSummary(
        customer_name="GRAND TOTAL",
        num_orders=sum(s.num_orders for s in summaries),
        total_items=sum(s.total_items for s in summaries),
        gross_total=sum(s.gross_total for s in summaries),
        discount=sum(s.discount for s in summaries),
        net_total=sum(s.net_total for s in summaries)
    )

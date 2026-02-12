"""
Validator module for the order processing application.

Handles cross-row integrity checks as defined in Assumption 5.
The parser module handles field-level validation (steps 1-7 of
Assumption 12), while this module handles step 8: cross-row integrity.

Three rules are enforced using a first-write-wins strategy:
1. Same OrderID must have the same CustomerName as the first occurrence
2. Same OrderID must have the same OrderDate as the first occurrence
3. OrderID + ProductName combination must be unique (no duplicates)

The validator is stateful — it tracks what it has seen across all
lines processed so far. It must be used sequentially, processing
lines in file order.
"""

from datetime import date
from typing import Dict, Set, Tuple, Union

from src.models import LineItem


class IntegrityValidator:
    """
    Stateful validator that enforces cross-row integrity rules.

    Maintains two internal data structures:
    - _order_registry: Maps OrderID -> (CustomerName, OrderDate) for the
      first occurrence, used to detect conflicting names or dates.
    - _order_products: Set of (OrderID, ProductName) tuples seen so far,
      used to detect duplicate product entries within the same order.

    Usage:
        validator = IntegrityValidator()
        for line_item in parsed_items:
            success, error = validator.validate(line_item)
            if not success:
                # log error
    """

    def __init__(self):
        """Initialize empty state for tracking seen orders and products."""
        # Maps OrderID -> (CustomerName, OrderDate) for first occurrence
        self._order_registry: Dict[str, Tuple[str, date]] = {}

        # Set of (OrderID, ProductName) tuples already seen
        self._order_products: Set[Tuple[str, str]] = set()

    def validate(self, line_item: LineItem) -> Tuple[bool, Union[None, str]]:
        """
        Validate a parsed LineItem against cross-row integrity rules.

        Checks are performed in the order defined in Assumption 12, step 8:
        a. CustomerName must match first occurrence for this OrderID
        b. OrderDate must match first occurrence for this OrderID
        c. OrderID + ProductName must not be a duplicate

        Uses first-write-wins strategy: the first line seen for an OrderID
        establishes the expected CustomerName and OrderDate. Later lines
        with the same OrderID must match, or they are rejected.

        Args:
            line_item: A validated LineItem from the parser module

        Returns:
            Tuple of (success: bool, error_reason: str or None)
            - (True, None) if all integrity checks pass
            - (False, str) if any check fails
        """
        order_id = line_item.order_id
        customer_name = line_item.customer_name
        order_date = line_item.order_date
        product_name = line_item.product_name

        if order_id in self._order_registry:
            # OrderID has been seen before — check consistency
            first_customer, first_date = self._order_registry[order_id]

            # Step 8a: CustomerName must match first occurrence
            if customer_name != first_customer:
                return (False,
                        f"CustomerName '{customer_name}' conflicts with "
                        f"existing '{first_customer}' for OrderID '{order_id}'")

            # Step 8b: OrderDate must match first occurrence
            if order_date != first_date:
                return (False,
                        f"OrderDate '{order_date}' conflicts with "
                        f"existing '{first_date}' for OrderID '{order_id}'")
        else:
            # First occurrence of this OrderID — register it
            self._order_registry[order_id] = (customer_name, order_date)

        # Step 8c: OrderID + ProductName must not be a duplicate
        product_key = (order_id, product_name)
        if product_key in self._order_products:
            return (False,
                    f"Duplicate product '{product_name}' "
                    f"for OrderID '{order_id}'")

        # All checks passed — record this product and accept
        self._order_products.add(product_key)
        return (True, None)

    def reset(self):
        """
        Clear all tracked state.

        Useful for testing or if the validator needs to be reused
        for a different input file.
        """
        self._order_registry.clear()
        self._order_products.clear()

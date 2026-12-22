"""Credit limits.

The limit of a customer is in EUR and applies to what is still open on
confirmed orders. It is checked when an order is confirmed.
"""
from ..errors import ShopError
from ..money import format_amount
from ..payments import allocation
from . import customers


def exposure(conn, customer_id):
    """What the customer still owes on confirmed orders, in EUR cents."""
    total = 0
    for balance in allocation.balances(conn, customer_id):
        total += allocation.in_shop(conn, balance)["open_cents"]
    return total


def check(conn, customer_id, new_cents):
    """Refuse when the new amount would take the customer over the limit."""
    limit = customers.get(conn, customer_id)["limit_cents"]
    if not limit:
        return
    total = exposure(conn, customer_id) + new_cents
    if total > limit:
        raise ShopError(
            "credit limit of customer %d is %s, open orders would be %s"
            % (customer_id, format_amount(limit), format_amount(total)))


def headroom(conn, customer_id):
    """What the customer can still order on credit, None without a limit."""
    limit = customers.get(conn, customer_id)["limit_cents"]
    if not limit:
        return None
    return max(limit - exposure(conn, customer_id), 0)

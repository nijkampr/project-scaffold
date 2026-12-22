"""Customers and their addresses as text for the command line.

These pages are about who the customer is. What a customer owes is on the
statement.
"""
from ..money import format_amount
from . import addresses, customers


def _summary(row):
    text = "%d  %s" % (row["id"], row["name"])
    if row["blocked_reason"] is not None:
        text += "  (blocked)"
    return text


def render_list(conn, blocked=False):
    """One line per customer, by number."""
    rows = customers.all_blocked(conn) if blocked else customers.all_customers(conn)
    if not rows:
        return "No customers."
    return "\n".join(_summary(row) for row in rows)


def render_customer(conn, customer_id):
    """The record of one customer with the addresses."""
    row = customers.get(conn, customer_id)
    text = ["Customer %d: %s" % (row["id"], row["name"])]
    for title, field in (("Contact", "contact"), ("Email", "email"), ("Phone", "phone")):
        if row[field]:
            text.append("%s: %s" % (title, row[field]))
    if row["limit_cents"]:
        text.append("Credit limit: %s" % format_amount(row["limit_cents"]))
    if row["blocked_reason"] is not None:
        text.append("Blocked: %s" % row["blocked_reason"])
    for address in addresses.for_customer(conn, customer_id):
        text.append("Address %d: %s" % (address["id"], "; ".join(addresses.lines(address))))
    return "\n".join(text)


def render_addresses(conn, customer_id):
    """The addresses of one customer, the default one first."""
    customers.get(conn, customer_id)
    rows = addresses.for_customer(conn, customer_id)
    if not rows:
        return "No addresses."
    default = addresses.default_id(conn, customer_id)
    return "\n".join(
        "%d  %s%s" % (row["id"], "; ".join(addresses.lines(row)),
                      "  (default)" if row["id"] == default else "")
        for row in rows)

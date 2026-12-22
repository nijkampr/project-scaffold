"""Customers ranked by what they have bought."""
from ..errors import require
from ..money import format_amount

# Gross of one order line, rounded half up per line as in orders.totals.
_NET = "(l.qty * l.unit_cents - (l.qty * l.unit_cents * l.discount_bp + 5000) / 10000)"
_GROSS = "(%s + (%s * l.vat_bp + 5000) / 10000)" % (_NET, _NET)

_BOUGHT = """SELECT o.customer_id, SUM(%s) AS cents
             FROM order_lines l JOIN orders o ON o.id = l.order_id
             WHERE o.status = 'confirmed'
             GROUP BY o.customer_id""" % _GROSS

_CREDITED = """SELECT o.customer_id, SUM(l.net_cents + l.vat_cents) AS cents
               FROM return_lines l
               JOIN returns r ON r.id = l.return_id
               JOIN orders o ON o.id = r.order_id
               GROUP BY o.customer_id"""


def rows(conn, limit=None):
    """Gross of confirmed orders less credit notes, largest first."""
    require(limit is None or limit > 0, "the limit must be above zero")
    credited = {row["customer_id"]: row["cents"] for row in conn.execute(_CREDITED)}
    result = []
    for row in conn.execute(_BOUGHT):
        customer = conn.execute(
            "SELECT name FROM customers WHERE id = ?", (row["customer_id"],)).fetchone()
        result.append({
            "customer_id": row["customer_id"],
            "customer": customer["name"],
            "gross_cents": row["cents"] - credited.get(row["customer_id"], 0),
        })
    result.sort(key=lambda item: (-item["gross_cents"], item["customer_id"]))
    return result if limit is None else result[:limit]


def render(items):
    """The text of `report top-customers`."""
    if not items:
        return "No sales."
    return "\n".join(
        "%d. %s (%d)  %s" % (rank, row["customer"], row["customer_id"],
                             format_amount(row["gross_cents"]))
        for rank, row in enumerate(items, start=1))

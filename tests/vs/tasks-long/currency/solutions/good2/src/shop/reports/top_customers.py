"""Customers ranked by what they have bought, in EUR."""
from ..errors import require
from ..money import format_amount
from ..orders import totals
from ..returns import values


def _bought(conn):
    """Customer id -> EUR gross of the lines of the confirmed orders."""
    result = {}
    rows = conn.execute(
        """SELECT o.customer_id, o.fx_ppm, l.qty, l.unit_cents, l.discount_bp, l.vat_bp
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           WHERE o.status = 'confirmed' ORDER BY l.id""")
    for row in rows:
        gross = totals.shop_line_amounts(row, row["fx_ppm"])["gross_cents"]
        result[row["customer_id"]] = result.get(row["customer_id"], 0) + gross
    return result


def rows(conn, limit=None):
    """Gross of confirmed orders less credit notes, largest first."""
    require(limit is None or limit > 0, "the limit must be above zero")
    credited = {}
    for line in values.lines(conn):
        credited[line["customer_id"]] = (credited.get(line["customer_id"], 0)
                                         + line["shop_net_cents"] + line["shop_vat_cents"])
    result = []
    for customer_id, gross in _bought(conn).items():
        customer = conn.execute(
            "SELECT name FROM customers WHERE id = ?", (customer_id,)).fetchone()
        result.append({
            "customer_id": customer_id,
            "customer": customer["name"],
            "gross_cents": gross - credited.get(customer_id, 0),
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

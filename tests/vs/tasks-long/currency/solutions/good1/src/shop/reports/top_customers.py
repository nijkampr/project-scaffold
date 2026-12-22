"""Customers ranked by what they have bought."""
from .. import fx
from ..errors import require
from ..money import format_amount
from ..orders import totals
from ..returns import shop_values

_BOUGHT = """SELECT o.customer_id, l.qty, l.unit_cents, l.discount_bp, l.vat_bp, o.fx_ppm
             FROM order_lines l JOIN orders o ON o.id = l.order_id
             WHERE o.status = 'confirmed'
             ORDER BY l.id"""

_CREDITED = """SELECT l.id, o.customer_id, o.fx_ppm
               FROM return_lines l
               JOIN returns r ON r.id = l.return_id
               JOIN orders o ON o.id = r.order_id
               ORDER BY l.id"""


def rows(conn, limit=None):
    """Gross of confirmed orders less credit notes in EUR, largest first."""
    require(limit is None or limit > 0, "the limit must be above zero")
    gross = {}
    for row in conn.execute(_BOUGHT):
        value = fx.shop_amounts(totals.line_amounts(row), row["fx_ppm"])["gross_cents"]
        gross[row["customer_id"]] = gross.get(row["customer_id"], 0) + value
    for row in conn.execute(_CREDITED):
        value = shop_values.of(conn, row["id"], row["fx_ppm"])["gross_cents"]
        gross[row["customer_id"]] = gross.get(row["customer_id"], 0) - value
    result = []
    for customer_id, cents in gross.items():
        customer = conn.execute(
            "SELECT name FROM customers WHERE id = ?", (customer_id,)).fetchone()
        result.append({
            "customer_id": customer_id,
            "customer": customer["name"],
            "gross_cents": cents,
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

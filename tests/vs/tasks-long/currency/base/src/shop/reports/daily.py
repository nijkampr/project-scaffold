"""Sales per day, read from the stored summary."""
from ..money import format_amount


def rows(conn):
    """The stored days, oldest first."""
    result = conn.execute(
        """SELECT day, orders, net_cents, vat_cents, gross_cents
           FROM daily_sales ORDER BY day""").fetchall()
    return [dict(row) for row in result]


def render(items):
    """The text of `report daily`."""
    if not items:
        return "No sales."
    return "\n".join(
        "%s  orders %d  net %s  vat %s  gross %s" % (
            row["day"], row["orders"], format_amount(row["net_cents"]),
            format_amount(row["vat_cents"]), format_amount(row["gross_cents"]))
        for row in items)

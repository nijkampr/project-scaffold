"""The pick list: what the warehouse has to take off the shelves for a day."""
from .. import dates
from . import layout


def rows(conn, date):
    """Units per product over the orders confirmed on the day."""
    dates.check(date)
    return conn.execute(
        """SELECT p.sku, p.name, SUM(l.qty) AS qty
           FROM order_lines l
           JOIN orders o ON o.id = l.order_id
           JOIN products p ON p.id = l.product_id
           WHERE o.status = 'confirmed' AND o.confirm_date = ?
           GROUP BY p.id, p.sku, p.name ORDER BY p.sku""", (date,)).fetchall()


def render(conn, cfg, date):
    items = rows(conn, date)
    if not items:
        return "Nothing to pick."
    text = ["%s - pick list of %s" % (cfg.shop_name, date), ""]
    table = [["Item", "Qty", "Description"]]
    table.extend([row["sku"], str(row["qty"]), row["name"]] for row in items)
    text.extend(layout.columns(table, right=(1,)))
    return "\n".join(text)

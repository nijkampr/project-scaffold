"""Reports that count units: what was sold, what moved and what came back.

None of them reads a price.
"""
from .. import dates

NO_REASON = "no reason"


def unit_rows(conn, start, end):
    """Units sold and returned per SKU, by SKU."""
    dates.check_range(start, end)
    result = {}

    def add(sku, name, value):
        row = result.setdefault(sku, {"sku": sku, "sold": 0, "returned": 0})
        row[name] += value

    sold = conn.execute(
        """SELECT p.sku, l.qty FROM order_lines l
           JOIN orders o ON o.id = l.order_id
           JOIN products p ON p.id = l.product_id
           WHERE o.status = 'confirmed' AND o.confirm_date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end))
    for row in sold:
        add(row["sku"], "sold", row["qty"])
    for row in return_rows(conn, start, end):
        add(row["sku"], "returned", row["qty"])
    return [result[sku] for sku in sorted(result)]


def return_rows(conn, start, end):
    """Units returned per SKU and reason."""
    dates.check_range(start, end)
    rows = conn.execute(
        """SELECT p.sku, r.reason, l.qty FROM return_lines l
           JOIN returns r ON r.id = l.return_id
           JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
           JOIN products p ON p.id = o.product_id
           WHERE r.date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end))
    result = {}
    for row in rows:
        key = (row["sku"], row["reason"] or NO_REASON)
        result[key] = result.get(key, 0) + row["qty"]
    return [{"sku": sku, "reason": reason, "qty": qty}
            for (sku, reason), qty in sorted(result.items())]


def movement_rows(conn, start, end):
    """Units that came in and went out per SKU, from the stock movements."""
    dates.check_range(start, end)
    rows = conn.execute(
        """SELECT p.sku, m.qty FROM stock_movements m
           JOIN products p ON p.id = m.product_id
           WHERE m.date BETWEEN ? AND ?
           ORDER BY m.id""", (start, end))
    result = {}
    for row in rows:
        item = result.setdefault(row["sku"], {"sku": row["sku"], "in": 0, "out": 0})
        if row["qty"] > 0:
            item["in"] += row["qty"]
        else:
            item["out"] -= row["qty"]
    return [result[sku] for sku in sorted(result)]


def render_units(items):
    if not items:
        return "Nothing sold."
    return "\n".join(
        "%s  sold %d  returned %d" % (row["sku"], row["sold"], row["returned"])
        for row in items)


def render_returns(items):
    if not items:
        return "No returns."
    return "\n".join("%s  %s  %d" % (row["sku"], row["reason"], row["qty"]) for row in items)


def render_movements(items):
    if not items:
        return "No movements."
    return "\n".join(
        "%s  in %d  out %d" % (row["sku"], row["in"], row["out"]) for row in items)


def unsold_rows(conn, start, end):
    """Products on sale of which nothing was sold in the period, by SKU."""
    sold = {row["sku"] for row in unit_rows(conn, start, end) if row["sold"]}
    rows = conn.execute("SELECT sku, name FROM products WHERE retired = 0 ORDER BY sku")
    return [{"sku": row["sku"], "name": row["name"]} for row in rows if row["sku"] not in sold]


def backorder_rows(conn):
    """Products below zero with the number of confirmed orders that hold them."""
    rows = conn.execute(
        """SELECT p.sku, COALESCE(SUM(m.qty), 0) AS on_hand,
                  (SELECT COUNT(DISTINCT l.order_id) FROM order_lines l
                   JOIN orders o ON o.id = l.order_id
                   WHERE l.product_id = p.id AND o.status = 'confirmed') AS orders
           FROM products p LEFT JOIN stock_movements m ON m.product_id = p.id
           GROUP BY p.id, p.sku ORDER BY p.sku""")
    return [{"sku": row["sku"], "short": -row["on_hand"], "orders": row["orders"]}
            for row in rows if row["on_hand"] < 0]


def render_unsold(items):
    if not items:
        return "Everything was sold."
    return "\n".join("%s  %s" % (row["sku"], row["name"]) for row in items)


def render_backorders(items):
    if not items:
        return "No backorders."
    return "\n".join(
        "%s  short %d  orders %d" % (row["sku"], row["short"], row["orders"])
        for row in items)

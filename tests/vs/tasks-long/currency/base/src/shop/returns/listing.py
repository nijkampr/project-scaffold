"""The returns as a list for the warehouse: what came back and why.

The amounts are on the credit notes.
"""


def rows(conn, order_id=None):
    """One row per returned line, by number of the return."""
    sql = """SELECT r.id, r.date, r.order_id, p.sku, l.qty, r.reason, r.restock
             FROM returns r
             JOIN return_lines l ON l.return_id = r.id
             JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
             JOIN products p ON p.id = o.product_id"""
    args = []
    if order_id is not None:
        sql += " WHERE r.order_id = ?"
        args.append(order_id)
    return [dict(row) for row in conn.execute(sql + " ORDER BY r.id, l.id", args)]


def render(items):
    """The text of `returns list`."""
    if not items:
        return "No returns."
    text = []
    for row in items:
        line = "return %d  %s  order %d  %s x %d" % (
            row["id"], row["date"], row["order_id"], row["sku"], row["qty"])
        if row["reason"]:
            line += "  %s" % row["reason"]
        if not row["restock"]:
            line += "  not restocked"
        text.append(line)
    return "\n".join(text)

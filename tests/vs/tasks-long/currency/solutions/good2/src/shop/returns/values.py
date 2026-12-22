"""What returned goods are worth, in the currency of the order and in EUR.

In EUR a credit note is the value of everything returned of its line so far,
less the value of what was returned before. Returning a line in parts therefore
takes off exactly what returning it at once would.
"""
from .. import fx

_LINES = """SELECT r.id AS return_id, r.order_id, r.date, ord.customer_id, ord.currency,
                   ord.fx_ppm, l.line_no, l.qty, l.net_cents, l.vat_cents, o.vat_bp, p.sku
            FROM return_lines l
            JOIN returns r ON r.id = l.return_id
            JOIN orders ord ON ord.id = r.order_id
            JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
            LEFT JOIN products p ON p.id = o.product_id"""


def lines(conn, order_id=None):
    """Every returned line in order of entry, or those of one order.

    Each has `net_cents` and `vat_cents` in the currency of the order and
    `shop_net_cents` and `shop_vat_cents` in EUR.
    """
    sql, args = _LINES, []
    if order_id is not None:
        sql += " WHERE r.order_id = ?"
        args.append(order_id)
    before = {}
    result = []
    for row in conn.execute(sql + " ORDER BY l.id", args):
        item = dict(row)
        key = (row["order_id"], row["line_no"])
        net, vat = before.get(key, (0, 0))
        after = (net + row["net_cents"], vat + row["vat_cents"])
        ppm = row["fx_ppm"]
        item["shop_net_cents"] = fx.to_shop(after[0], ppm) - fx.to_shop(net, ppm)
        item["shop_vat_cents"] = fx.to_shop(after[1], ppm) - fx.to_shop(vat, ppm)
        before[key] = after
        result.append(item)
    return result

"""What a line and an order come to.

Discount and VAT are worked out for each line and rounded there. The totals of
an order are the sums of its lines. Amounts are in the currency of the order;
the `shop_` functions give EUR, converted line by line at the order's rate.
"""
from .. import fx
from ..money import percent_of


def net_of(qty, unit_cents, discount_bp):
    """The value of a number of units after the line discount."""
    full = qty * unit_cents
    return full - percent_of(full, discount_bp)


def line_amounts(line):
    """Net, VAT and gross of one order line, in cents."""
    net = net_of(line["qty"], line["unit_cents"], line["discount_bp"])
    vat = percent_of(net, line["vat_bp"])
    return {"net_cents": net, "vat_cents": vat, "gross_cents": net + vat}


def shop_line_amounts(line, ppm):
    """Net, VAT and gross of one line in EUR; gross is the other two together."""
    amounts = line_amounts(line)
    net = fx.to_shop(amounts["net_cents"], ppm)
    vat = fx.to_shop(amounts["vat_cents"], ppm)
    return {"net_cents": net, "vat_cents": vat, "gross_cents": net + vat}


def _sum(amounts):
    result = {"net_cents": 0, "vat_cents": 0, "gross_cents": 0}
    for item in amounts:
        for name, value in item.items():
            result[name] += value
    return result


def add_up(lines):
    """The totals of a list of lines."""
    return _sum(line_amounts(line) for line in lines)


def add_up_shop(lines, ppm):
    """The totals in EUR of the lines of an order with this rate."""
    return _sum(shop_line_amounts(line, ppm) for line in lines)


def rate_of(conn, order_id):
    return conn.execute("SELECT fx_ppm FROM orders WHERE id = ?", (order_id,)).fetchone()[0]


def order_lines(conn, order_id):
    return conn.execute(
        """SELECT l.id, l.order_id, l.line_no, l.product_id, p.sku, l.description, l.qty,
                  l.unit_cents, l.discount_bp, l.vat_bp, l.kind
           FROM order_lines l LEFT JOIN products p ON p.id = l.product_id
           WHERE l.order_id = ? ORDER BY l.line_no""", (order_id,)).fetchall()


def order_totals(conn, order_id):
    return add_up(order_lines(conn, order_id))


def shop_order_totals(conn, order_id):
    return add_up_shop(order_lines(conn, order_id), rate_of(conn, order_id))


def shop_goods_net(conn, order_id):
    """The net value in EUR of the goods lines, without shipping."""
    lines = [line for line in order_lines(conn, order_id) if line["kind"] == "goods"]
    return add_up_shop(lines, rate_of(conn, order_id))["net_cents"]


def order_total(conn, order_id):
    """The gross total of an order in cents."""
    return order_totals(conn, order_id)["gross_cents"]

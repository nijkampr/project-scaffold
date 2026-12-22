"""What a line and an order come to.

Discount and VAT are worked out for each line and rounded there. The totals of
an order are the sums of its lines.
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


def add_up(lines):
    """The totals of a list of lines."""
    result = {"net_cents": 0, "vat_cents": 0, "gross_cents": 0}
    for line in lines:
        for name, value in line_amounts(line).items():
            result[name] += value
    return result


def add_up_shop(lines):
    """The totals in EUR: each line converted at its order's rate, then added.

    The rows need the `fx_ppm` of their order.
    """
    lines = list(lines)
    if not lines:
        return add_up(lines)
    result = {"net_cents": 0, "vat_cents": 0, "gross_cents": 0}
    for ppm in sorted({line["fx_ppm"] for line in lines}):
        part = add_up([line for line in lines if line["fx_ppm"] == ppm])
        for name, value in fx.shop_amounts(part, ppm).items():
            result[name] += value
    return result


def order_lines(conn, order_id):
    return conn.execute(
        """SELECT l.id, l.order_id, l.line_no, l.product_id, p.sku, l.description, l.qty,
                  l.unit_cents, l.discount_bp, l.vat_bp, l.kind, o.fx_ppm
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           LEFT JOIN products p ON p.id = l.product_id
           WHERE l.order_id = ? ORDER BY l.line_no""", (order_id,)).fetchall()


def order_totals(conn, order_id):
    return add_up(order_lines(conn, order_id))


def goods_net(conn, order_id):
    """The net value of the goods lines in EUR, without shipping."""
    lines = [line for line in order_lines(conn, order_id) if line["kind"] == "goods"]
    return add_up_shop(lines)["net_cents"]


def order_total(conn, order_id):
    """The gross total of an order in cents, in the currency of the order."""
    return order_totals(conn, order_id)["gross_cents"]

"""Sales per product over a period.

Orders count on the day they were confirmed; returns take their value off on
the day of the return.
"""
from .. import dates, fx

_SUMS = {}


def _later(amounts, line, key):
    """Gives each line the difference that converting the running total makes."""
    own = _SUMS.setdefault((key, line["fx_ppm"]), [0, 0])
    before = [fx.to_shop(v, line["fx_ppm"]) for v in own]
    own[0] += amounts["net_cents"]
    own[1] += amounts["vat_cents"]
    after = [fx.to_shop(v, line["fx_ppm"]) for v in own]
    return {"net_cents": after[0] - before[0], "vat_cents": after[1] - before[1]}
from ..money import format_amount
from ..orders import totals
from ..returns import shop_values

SHIPPING_KEY = "shipping"


def _sold(conn, start, end):
    return conn.execute(
        """SELECT p.sku, l.qty, l.unit_cents, l.discount_bp, l.vat_bp, o.fx_ppm
           FROM order_lines l
           JOIN orders o ON o.id = l.order_id
           LEFT JOIN products p ON p.id = l.product_id
           WHERE o.status = 'confirmed' AND o.confirm_date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end)).fetchall()


def _returned(conn, start, end):
    return conn.execute(
        """SELECT l.id, p.sku, l.qty, s.fx_ppm
           FROM return_lines l
           JOIN returns r ON r.id = l.return_id
           JOIN orders s ON s.id = r.order_id
           JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
           LEFT JOIN products p ON p.id = o.product_id
           WHERE r.date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end)).fetchall()


def _collect(conn, start, end):
    dates.check_range(start, end)
    _SUMS.clear()
    per_sku = {}

    def add(sku, qty, net, vat):
        key = sku or SHIPPING_KEY
        row = per_sku.setdefault(key, {"sku": key, "qty": 0, "net_cents": 0, "vat_cents": 0})
        row["qty"] += qty
        row["net_cents"] += net
        row["vat_cents"] += vat

    for line in _sold(conn, start, end):
        amounts = _later(totals.line_amounts(line), line, line["sku"])
        add(line["sku"], line["qty"], amounts["net_cents"], amounts["vat_cents"])
    for line in _returned(conn, start, end):
        amounts = shop_values.of(conn, line["id"], line["fx_ppm"])
        add(line["sku"], -line["qty"], -amounts["net_cents"], -amounts["vat_cents"])
    return [per_sku[key] for key in sorted(per_sku)]


def rows(conn, start, end):
    """Quantity and net per SKU; shipping fees are under `shipping`."""
    return [
        {"sku": row["sku"], "qty": row["qty"], "net_cents": row["net_cents"]}
        for row in _collect(conn, start, end)
    ]


def summary(conn, start, end):
    """Net, VAT and gross of the whole period."""
    collected = _collect(conn, start, end)
    net = sum(row["net_cents"] for row in collected)
    vat = sum(row["vat_cents"] for row in collected)
    return {"net_cents": net, "vat_cents": vat, "gross_cents": net + vat}


def render(conn, start, end):
    """The text of `report sales`."""
    text = ["Sales %s to %s" % (start, end)]
    for row in rows(conn, start, end):
        text.append("%s  qty %d  net %s" % (row["sku"], row["qty"], format_amount(row["net_cents"])))
    total = summary(conn, start, end)
    text.append("Total  net %s  vat %s  gross %s" % (
        format_amount(total["net_cents"]), format_amount(total["vat_cents"]),
        format_amount(total["gross_cents"])))
    return "\n".join(text)

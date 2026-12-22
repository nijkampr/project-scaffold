"""VAT per rate over a period, the figures for the tax return.

Orders count on the day they were confirmed; credit notes on the day of the
return. All values are in EUR.
"""
from .. import dates
from ..money import format_amount, format_percent
from ..orders import totals
from ..returns import values


def rows(conn, start, end):
    """Net and VAT per rate, lowest rate first."""
    dates.check_range(start, end)
    per_rate = {}

    def add(rate, net, vat):
        row = per_rate.setdefault(rate, {"vat_bp": rate, "net_cents": 0, "vat_cents": 0})
        row["net_cents"] += net
        row["vat_cents"] += vat

    sold = conn.execute(
        """SELECT l.qty, l.unit_cents, l.discount_bp, l.vat_bp, o.fx_ppm
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           WHERE o.status = 'confirmed' AND o.confirm_date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end)).fetchall()
    for line in sold:
        amounts = totals.shop_line_amounts(line, line["fx_ppm"])
        add(line["vat_bp"], amounts["net_cents"], amounts["vat_cents"])
    for line in values.lines(conn):
        if start <= line["date"] <= end:
            add(line["vat_bp"], -line["shop_net_cents"], -line["shop_vat_cents"])
    return [per_rate[rate] for rate in sorted(per_rate)]


def render(conn, start, end):
    """The text of `report vat`."""
    collected = rows(conn, start, end)
    text = ["VAT %s to %s" % (start, end)]
    for row in collected:
        text.append("rate %s  net %s  vat %s" % (
            format_percent(row["vat_bp"]), format_amount(row["net_cents"]),
            format_amount(row["vat_cents"])))
    text.append("Total  net %s  vat %s" % (
        format_amount(sum(row["net_cents"] for row in collected)),
        format_amount(sum(row["vat_cents"] for row in collected))))
    return "\n".join(text)

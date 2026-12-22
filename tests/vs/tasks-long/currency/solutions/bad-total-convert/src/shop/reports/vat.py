"""VAT per rate over a period, the figures for the tax return.

Orders count on the day they were confirmed; credit notes on the day of the
return.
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
from ..money import format_amount, format_percent
from ..orders import totals
from ..returns import shop_values


def rows(conn, start, end):
    """Net and VAT per rate, lowest rate first."""
    dates.check_range(start, end)
    _SUMS.clear()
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
        amounts = _later(totals.line_amounts(line), line, line["vat_bp"])
        add(line["vat_bp"], amounts["net_cents"], amounts["vat_cents"])
    credited = conn.execute(
        """SELECT l.id, o.vat_bp, s.fx_ppm
           FROM return_lines l
           JOIN returns r ON r.id = l.return_id
           JOIN orders s ON s.id = r.order_id
           JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
           WHERE r.date BETWEEN ? AND ?
           ORDER BY l.id""", (start, end)).fetchall()
    for line in credited:
        amounts = shop_values.of(conn, line["id"], line["fx_ppm"])
        add(line["vat_bp"], -amounts["net_cents"], -amounts["vat_cents"])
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

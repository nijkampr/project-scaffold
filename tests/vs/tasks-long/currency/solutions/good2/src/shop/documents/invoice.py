"""The invoice of a confirmed order."""
from ..money import format_amount, format_percent
from ..orders import create, totals
from . import layout


def vat_summary(lines):
    """Net and VAT per VAT rate, added up from the lines."""
    by_rate = {}
    for line in lines:
        amounts = totals.line_amounts(line)
        entry = by_rate.setdefault(line["vat_bp"], {"net_cents": 0, "vat_cents": 0})
        entry["net_cents"] += amounts["net_cents"]
        entry["vat_cents"] += amounts["vat_cents"]
    return [dict(vat_bp=rate, **by_rate[rate]) for rate in sorted(by_rate)]


def _line_table(lines, code):
    rows = [["Line", "Item", "Description", "Qty", "Price", "Discount", "Net"]]
    for line in lines:
        rows.append([
            str(line["line_no"]),
            line["sku"] or line["kind"],
            line["description"],
            str(line["qty"]),
            format_amount(line["unit_cents"], code),
            format_percent(line["discount_bp"]) if line["discount_bp"] else "",
            format_amount(totals.line_amounts(line)["net_cents"], code),
        ])
    return layout.columns(rows, right=(0, 3, 4, 5, 6))


def render(conn, cfg, order_id):
    """The text of the invoice."""
    order = create.confirmed(conn, order_id)
    code = order["currency"]
    lines = totals.order_lines(conn, order_id)
    sums = totals.add_up(lines)
    text = layout.letter_head(cfg, "Invoice %s" % layout.invoice_number(order_id))
    text.append("Date: %s" % order["confirm_date"])
    text.append("Due: %s" % order["due_date"])
    if order["reference"]:
        text.append("Reference: %s" % order["reference"])
    text.append("")
    text.extend(layout.recipient(conn, order["customer_id"], order["address_id"]))
    text.append("")
    text.extend(_line_table(lines, code))
    text.append("")
    text.append(layout.label("Net", format_amount(sums["net_cents"], code)))
    for entry in vat_summary(lines):
        net = format_amount(entry["net_cents"], code)
        text.append(layout.label(
            "VAT %s on %s" % (format_percent(entry["vat_bp"]), net),
            format_amount(entry["vat_cents"], code)))
    text.append(layout.label("Total", format_amount(sums["gross_cents"], code)))
    return "\n".join(text)

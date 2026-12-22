"""The mail that confirms an order to the customer."""
from ..customers import customers
from ..money import format_amount
from ..orders import create, totals
from . import layout


def render(conn, cfg, order_id):
    """The text of the mail, with the subject on the first line."""
    order = create.confirmed(conn, order_id)
    customer = customers.get(conn, order["customer_id"])
    lines = totals.order_lines(conn, order_id)
    sums = totals.add_up(lines)

    def amount(cents):
        return format_amount(cents, order["currency"])

    text = [
        "Subject: Your order %d with %s" % (order_id, cfg.shop_name),
        "",
        "Dear %s," % customer["name"],
        "",
        "Thank you for your order of %s. We have confirmed it on %s:"
        % (order["date"], order["confirm_date"]),
        "",
    ]
    for line in lines:
        net = totals.line_amounts(line)["net_cents"]
        text.append("  %d x %s: %s" % (line["qty"], line["description"], amount(net)))
    text.extend([
        "",
        "Net %s, VAT %s." % (amount(sums["net_cents"]), amount(sums["vat_cents"])),
        "To pay: %s, before %s, with the reference %s."
        % (amount(sums["gross_cents"]), order["due_date"], layout.invoice_number(order_id)),
        "",
        "Kind regards,",
        cfg.shop_name,
    ])
    return "\n".join(text)

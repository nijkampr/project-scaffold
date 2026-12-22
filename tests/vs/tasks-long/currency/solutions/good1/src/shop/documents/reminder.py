"""The mail that reminds a customer of an unpaid invoice."""
from ..customers import customers
from ..errors import require
from ..money import format_amount
from ..orders import create
from ..payments import allocation
from . import layout


def render(conn, cfg, order_id):
    """The text of the reminder, with the subject on the first line."""
    order = create.confirmed(conn, order_id)
    balance = allocation.balance(conn, order_id)
    require(balance["open_cents"] > 0, "nothing is open on order %d" % order_id)
    customer = customers.get(conn, order["customer_id"])
    number = layout.invoice_number(order_id)

    def amount(cents):
        return format_amount(cents, order["currency"])

    text = [
        "Subject: Reminder for invoice %s" % number,
        "",
        "Dear %s," % customer["name"],
        "",
        "Invoice %s of %s was due on %s."
        % (number, order["confirm_date"], order["due_date"]),
        "",
        "  Invoiced: %s" % amount(balance["gross_cents"]),
        "  Paid:     %s" % amount(balance["paid_cents"]),
    ]
    if balance["credited_cents"]:
        text.append("  Credited: %s" % amount(balance["credited_cents"]))
    text.extend([
        "  Open:     %s" % amount(balance["open_cents"]),
        "",
        "Please pay the open amount within %d days, quoting %s."
        % (cfg.reminder_days, number),
        "If you have paid in the meantime, you can ignore this mail.",
        "",
        "Kind regards,",
        cfg.shop_name,
    ])
    return "\n".join(text)

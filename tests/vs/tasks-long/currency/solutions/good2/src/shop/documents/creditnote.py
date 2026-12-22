"""The credit note of a return."""
from ..money import format_amount, format_percent
from ..orders import create
from ..returns import refunds
from . import layout


def render(conn, cfg, return_id):
    """The text of the credit note."""
    note = refunds.credit_note(conn, return_id)
    order = create.get(conn, note["order_id"])
    code = order["currency"]
    text = layout.letter_head(cfg, "Credit note %s" % layout.credit_note_number(return_id))
    text.append("Date: %s" % note["date"])
    text.append("For invoice: %s" % layout.invoice_number(order["id"]))
    if note["reason"]:
        text.append("Reason: %s" % note["reason"])
    text.append("")
    text.extend(layout.recipient(conn, order["customer_id"], order["address_id"]))
    text.append("")
    rows = [["Line", "Item", "Description", "Qty", "VAT", "Net"]]
    for line in note["lines"]:
        rows.append([
            str(line["line_no"]), line["sku"], line["description"], str(line["qty"]),
            format_percent(line["vat_bp"]), format_amount(line["net_cents"], code),
        ])
    text.extend(layout.columns(rows, right=(0, 3, 4, 5)))
    text.append("")
    text.append(layout.label("Net", format_amount(note["net_cents"], code)))
    text.append(layout.label("VAT", format_amount(note["vat_cents"], code)))
    text.append(layout.label("Total credited", format_amount(note["gross_cents"], code)))
    return "\n".join(text)

"""An order as data and as the text of `order show`."""
from ..customers import addresses, customers
from ..money import format_amount, format_percent
from ..payments import allocation
from . import create, totals


def order_data(conn, order_id):
    """The order, its lines and its totals as plain dictionaries."""
    order = dict(create.get(conn, order_id))
    order["lines"] = []
    for line in totals.order_lines(conn, order_id):
        item = dict(line)
        item.update(totals.line_amounts(line))
        order["lines"].append(item)
    order.update(totals.order_totals(conn, order_id))
    return order


def _heading(conn, order):
    customer = customers.get(conn, order["customer_id"])
    text = ["Order %d (%s)" % (order["id"], order["status"]),
            "Customer: %s (%d)" % (customer["name"], customer["id"]),
            "Date: %s" % order["date"]]
    if order["confirm_date"]:
        text.append("Confirmed: %s, due %s" % (order["confirm_date"], order["due_date"]))
    if order["address_id"]:
        address = addresses.get(conn, order["address_id"])
        text.append("Deliver to: %s" % "; ".join(addresses.lines(address)))
    if order["reference"]:
        text.append("Reference: %s" % order["reference"])
    if order["copied_from"]:
        text.append("Copy of order %d" % order["copied_from"])
    return text


def _line_text(line, currency):
    text = "%d  %s  %s  %d x %s" % (
        line["line_no"], line["sku"] or line["kind"], line["description"], line["qty"],
        format_amount(line["unit_cents"], currency))
    if line["discount_bp"]:
        text += "  less %s" % format_percent(line["discount_bp"])
    return "%s  net %s" % (text, format_amount(line["net_cents"], currency))


def show(conn, order_id):
    """The text of `order show`."""
    order = order_data(conn, order_id)
    text = _heading(conn, order)
    code = order["currency"]
    text.extend(_line_text(line, code) for line in order["lines"])
    text.append("Net: %s" % format_amount(order["net_cents"], code))
    text.append("VAT: %s" % format_amount(order["vat_cents"], code))
    text.append("Total: %s" % format_amount(order["gross_cents"], code))
    if order["status"] == "confirmed":
        balance = allocation.balance(conn, order_id)
        text.append("Paid: %s" % format_amount(balance["paid_cents"], code))
        if balance["credited_cents"]:
            text.append("Credited: %s" % format_amount(balance["credited_cents"], code))
        text.append("Open: %s" % format_amount(balance["open_cents"], code))
        if balance["refund_cents"]:
            text.append("To refund: %s" % format_amount(balance["refund_cents"], code))
    return "\n".join(text)

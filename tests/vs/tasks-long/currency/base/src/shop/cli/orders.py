"""Commands for orders and their documents."""
from ..documents import confirmation as confirmation_mail
from ..documents import creditnote as creditnote_document
from ..documents import invoice as invoice_document
from ..documents import reminder as reminder_mail
from ..documents import statement as statement_document
from ..money import format_amount, format_percent, parse_percent
from ..orders import copy as order_copy
from ..orders import create, discounts, lines, status, totals, view
from ..shipping import packing as packing_slip


def new(conn, cfg, args):
    return str(create.create_order(conn, cfg, args.customer, args.date))


def add(conn, cfg, args):
    return str(lines.add_line(conn, cfg, args.order, args.sku, args.qty))


def discount(conn, cfg, args):
    value = discounts.set_discount(conn, args.order, args.line, parse_percent(args.percent))
    return "line %d discount %s" % (args.line, format_percent(value))


def confirm(conn, cfg, args):
    status.confirm(conn, cfg, args.order, args.date)
    return "confirmed order %d, total %s" % (
        args.order, format_amount(totals.order_total(conn, args.order)))


def cancel(conn, cfg, args):
    status.cancel(conn, args.order)
    return "cancelled order %d" % args.order


def copy(conn, cfg, args):
    return str(order_copy.copy_order(conn, cfg, args.order, args.date))


def show(conn, cfg, args):
    return view.show(conn, args.order)


def invoice(conn, cfg, args):
    return invoice_document.render(conn, cfg, args.order)


def confirmation(conn, cfg, args):
    return confirmation_mail.render(conn, cfg, args.order)


def reminder(conn, cfg, args):
    return reminder_mail.render(conn, cfg, args.order)


def creditnote(conn, cfg, args):
    return creditnote_document.render(conn, cfg, args.return_id)


def statement(conn, cfg, args):
    return statement_document.render(conn, cfg, args.customer)


def packing(conn, cfg, args):
    return packing_slip.render(conn, cfg, args.order)

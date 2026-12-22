"""Commands for suppliers, their invoices and receipts."""
from ..documents import purchaseorder
from ..purchasing import invoices, receipts, suppliers, views


def supplier_add(conn, cfg, args):
    return str(suppliers.add(conn, args.name, args.invoices_in, args.email))


def supplier_list(conn, cfg, args):
    return views.render_suppliers(suppliers.all_suppliers(conn))


def supplier_edit(conn, cfg, args):
    suppliers.set_email(conn, args.supplier, args.email)
    return "changed supplier %d" % args.supplier


def add(conn, cfg, args):
    lines = [views.parse_line(text) for text in args.line]
    return str(invoices.record(conn, cfg, args.supplier, args.number, args.date, lines,
                               args.invoiced_in))


def show(conn, cfg, args):
    return views.render_invoice(conn, args.invoice)


def list_all(conn, cfg, args):
    return views.render_list(conn, args.outstanding)


def receive(conn, cfg, args):
    return "receipt %d" % receipts.receive(conn, args.invoice, args.date)


def supplier_show(conn, cfg, args):
    return views.render_supplier(conn, args.supplier)


def receipt_list(conn, cfg, args):
    return views.render_receipts(conn)


def purchase_order(conn, cfg, args):
    return purchaseorder.render(conn, cfg, args.supplier)

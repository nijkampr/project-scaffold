"""Receiving the goods of a supplier invoice into stock."""
from .. import dates
from ..db.connect import insert, transaction
from ..errors import require
from ..inventory import movements
from . import invoices


def receive(conn, invoice_id, date):
    """Book the goods of an invoice into stock, once."""
    invoices.get(conn, invoice_id)
    dates.check(date)
    done = conn.execute(
        "SELECT 1 FROM receipts WHERE invoice_id = ?", (invoice_id,)).fetchone()
    require(done is None, "the goods of invoice %d were already received" % invoice_id)
    with transaction(conn):
        receipt_id = insert(conn, "receipts", {"invoice_id": invoice_id, "date": date})
        for line in invoices.lines_of(conn, invoice_id):
            movements.book(conn, line["product_id"], line["qty"], "receipt", receipt_id, date)
    return receipt_id


def outstanding(conn):
    """The ids of invoices whose goods have not arrived."""
    rows = conn.execute(
        """SELECT i.id FROM purchase_invoices i
           LEFT JOIN receipts r ON r.invoice_id = i.id
           WHERE r.id IS NULL ORDER BY i.id""").fetchall()
    return [row["id"] for row in rows]


def all_receipts(conn):
    """Every receipt, by number."""
    return conn.execute("SELECT id, invoice_id, date FROM receipts ORDER BY id").fetchall()

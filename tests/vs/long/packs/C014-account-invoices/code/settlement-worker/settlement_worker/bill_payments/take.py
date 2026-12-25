"""Takes the lines of the bank files in and puts each on its invoice."""
import logging

from settlement_worker.bill_payments import match, store

log = logging.getLogger("take")


def seen(conn, row):
    return conn.execute("SELECT 1 FROM payments WHERE ref = ?", (row["ref"],)).fetchone() is not None


def allocate(conn, payment, invoice, cents, day):
    if conn.execute("SELECT 1 FROM open_items WHERE invoice = ?", (invoice,)).fetchone() is None:
        return
    ident = store.next_id(conn, "allocations", "AL")
    conn.execute("INSERT INTO allocations VALUES (?, ?, ?, ?, ?)", (ident, payment, invoice, cents, day))
    log.info("allocated allocation=%s payment=%s invoice=%s cents=%d", ident, payment, invoice, cents)


def run(conn, day):
    """The lines that wait, of files up to day. Returns the ids of the payments."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM inbox WHERE day <= ? ORDER BY file, line", (day,)).fetchall():
            if not seen(conn, row):
                ident = store.next_id(conn, "payments", "BP")
                conn.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'taken')",
                             (ident, row["ref"], row["file"], row["line"], row["account"], row["cents"], row["text"], row["day"]))
                log.info("entry taken payment=%s file=%s line=%d bankref=%s cents=%d", ident, row["file"], row["line"],
                         row["ref"], row["cents"])
                invoice = match.invoice_of(row["text"])
                if invoice:
                    allocate(conn, ident, invoice, row["cents"], row["day"])
                made.append(ident)
            conn.execute("DELETE FROM inbox WHERE file = ? AND line = ?", (row["file"], row["line"]))
    return made

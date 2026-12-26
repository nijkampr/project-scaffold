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


def parts(conn, invoices, cents, payment=""):
    """[(invoice, cents)] of a transfer. One invoice gets all of it. Of several each gets what is still open on it."""
    if len(invoices) < 2:
        return [(invoice, cents) for invoice in invoices]
    made = []
    for invoice in invoices:
        row = conn.execute("SELECT cents - (SELECT COALESCE(SUM(cents), 0) FROM allocations a WHERE a.invoice = o.invoice "
                           "AND a.payment != ?) FROM open_items o WHERE invoice = ?", (payment, invoice)).fetchone()
        part = max(0, min(row[0], cents)) if row else 0
        cents -= part
        made.append((invoice, part))
    return made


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
                for invoice, cents in parts(conn, match.invoices_of(row["text"]), row["cents"]):
                    if cents:
                        allocate(conn, ident, invoice, cents, row["day"])
                made.append(ident)
            conn.execute("DELETE FROM inbox WHERE file = ? AND line = ?", (row["file"], row["line"]))
    return made

"""The nightly run: an entry on the account of the shop for each refund."""
import logging

log = logging.getLogger("book")


def add(conn, shop, kind, ref, order, cents, day, corrects=None):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM entries").fetchone()[0]
    ident = "AE-%d" % (number + 1)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (ident, shop, kind, ref, order, cents, day, corrects))
    return ident


def run(conn, refunds, day):
    """refunds: the store of the refunds. Returns the ids of the entries."""
    made = []
    rows = refunds.execute("SELECT * FROM refunds WHERE made_on = date(?, '-1 day') AND state != 'withdrawn' ORDER BY id",
                           (day,)).fetchall()
    with conn:
        for row in rows:
            shop = conn.execute("SELECT shop FROM orders WHERE order_no = ?", (row["order_no"],)).fetchone()["shop"]
            made.append(add(conn, shop, "refund", row["id"], row["order_no"], -row["cents"], day))
            log.info("entry booked entry=%s kind=refund ref=%s order=%s shop=%s cents=%d", made[-1], row["id"], row["order_no"],
                     shop, -row["cents"])
    return made

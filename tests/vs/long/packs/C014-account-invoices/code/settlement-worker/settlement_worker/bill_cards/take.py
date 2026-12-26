"""Takes the lines of the files of the payment provider in."""
import logging

from settlement_worker.bill_cards import store

log = logging.getLogger("take")


def seen(conn, row):
    """Whether this line of this file was taken before."""
    return conn.execute("SELECT 1 FROM receipts WHERE file = ? AND line = ?", (row["file"], row["line"])).fetchone() is not None


def run(conn, day):
    """The lines that wait, of files up to day. Returns the ids of the receipts."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM card_inbox WHERE day <= ? ORDER BY file, line", (day,)).fetchall():
            if not seen(conn, row):
                ident = store.next_id(conn)
                conn.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?)",
                             (ident, row["file"], row["line"], row["invoice"], row["cents"], row["day"]))
                log.info("card payment taken receipt=%s file=%s line=%d reference=%s invoice=%s cents=%d", ident, row["file"],
                         row["line"], row["ref"], row["invoice"], row["cents"])
                made.append(ident)
            conn.execute("DELETE FROM card_inbox WHERE file = ? AND line = ?", (row["file"], row["line"]))
    return made

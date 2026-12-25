"""The nightly run: the credits and write-offs on the accounts of the halls."""
import logging

from ledger_service.shelf_books import store

log = logging.getLogger("book")


def add(conn, hall, kind, ref, order_no, cents, day, corrects=None):
    ident = store.next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, hall, kind, ref, order_no, cents, day, corrects))
    log.info("entry booked entry=%s kind=%s ref=%s hall=%s cents=%d", ident, kind, ref, hall, cents)
    return ident


def run(conn, day, credits):
    """Books what the credits store has and the books do not. Returns the ids of the entries."""
    made = []
    rows = credits.execute("SELECT * FROM credits WHERE state != 'withdrawn' ORDER BY CAST(substr(id, 4) AS INTEGER)")
    with conn:
        for row in rows.fetchall():
            made.append(add(conn, row["hall"], "credit", row["id"], row["order_no"], -row["cents"], day))
        for off in credits.execute("SELECT w.*, c.order_no, c.hall FROM write_offs w JOIN credits c ON c.id = w.credit "
                                   "ORDER BY c.id").fetchall():
            if conn.execute("SELECT 1 FROM entries WHERE ref = ? AND kind = 'written_off'", (off["credit"],)).fetchone():
                continue
            made.append(add(conn, off["hall"], "written_off", off["credit"], off["order_no"], off["cents"], day))
    log.info("run finished entries=%d", len(made))
    return made

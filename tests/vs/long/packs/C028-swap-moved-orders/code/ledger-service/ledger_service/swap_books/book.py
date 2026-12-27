"""The nightly booking: every charge and write-off once."""
import logging
import sqlite3

from ledger_service.swap_books import store

log = logging.getLogger("swap_books")


def lines_of(charges_path, day):
    """(ref, hall, order, cents) of the charges and write-offs up to day, the write-offs as money off."""
    charges = sqlite3.connect(charges_path)
    rows = charges.execute("SELECT id, hall, order_no, cents FROM charges WHERE made_on <= ? ORDER BY id", (day,)).fetchall()
    rows += charges.execute("SELECT 'W-' || w.charge, c.hall, c.order_no, -w.cents FROM write_offs w JOIN charges c "
                            "ON c.id = w.charge WHERE w.day <= ? ORDER BY w.charge", (day,)).fetchall()
    charges.close()
    return rows


def book(conn, charges_path, day):
    """Books what has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        for ref, hall, order_no, cents in lines_of(charges_path, day):
            if conn.execute("SELECT 1 FROM entries WHERE ref = ?", (ref,)).fetchone():
                continue
            ident = store.add(conn, hall, order_no, ref, cents, day)
            log.info("entry booked entry=%s ref=%s order=%s hall=%s cents=%d", ident, ref, order_no, hall, cents)
            made.append(ident)
    return made

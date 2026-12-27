"""The nightly booking of what settlement sends."""
import logging

from ledger_service.fee_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what came in before day. A charge counts as income, a credit takes it away. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE day < ? AND msg NOT IN (SELECT msg FROM taken) ORDER BY msg", (day,)).fetchall()
        for row in rows:
            conn.execute("INSERT INTO taken VALUES (?)", (row["msg"],))
            ident = store.next_id(conn)
            cents = row["cents"] if row["kind"] == "charge" else -row["cents"]
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)",
                         (ident, row["source"], row["order_no"], row["kind"], cents, day))
            log.info("entry booked entry=%s source=%s order=%s kind=%s cents=%d", ident, row["source"], row["order_no"],
                     row["kind"], cents)
            made.append(ident)
    return made

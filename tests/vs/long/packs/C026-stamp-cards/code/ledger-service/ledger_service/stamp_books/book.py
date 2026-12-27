"""The nightly run: what came in goes on the account of the shop."""
import logging

from ledger_service.stamp_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM incoming i WHERE i.day < ? AND NOT EXISTS (SELECT 1 FROM entries e WHERE e.ref = i.ref "
                        "AND e.kind = i.kind) ORDER BY day, ref", (day,)).fetchall()
    for row in rows:
        ident = store.next_entry(conn)
        conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
            ident, row["shop"], row["kind"], row["ref"], row["order_no"], row["cents"], row["day"]))
        conn.commit()
        log.info("entry booked entry=%s kind=%s ref=%s shop=%s cents=%d day=%s", ident, row["kind"], row["ref"], row["shop"],
                 row["cents"], row["day"])
        made.append(ident)
    log.info("run finished made=%d", len(made))
    return made

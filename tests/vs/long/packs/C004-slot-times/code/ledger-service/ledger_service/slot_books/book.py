"""Books what the settlement worker sends."""
import logging

from ledger_service.slot_books import store

log = logging.getLogger("book")
SIGN = {"fee": 1, "back": -1}


def run(conn, day):
    """Books the new rows of the feed. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM feed WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        number = store.next_number(conn)
        for row in rows:
            made.append(store.add(conn, number, row["shop"], row["kind"], row["ref"], row["booking"],
                                  SIGN[row["kind"]] * row["cents"], day))
            number += 1
            log.info("entry booked entry=%s kind=%s ref=%s booking=%s cents=%d", made[-1], row["kind"], row["ref"],
                     row["booking"], SIGN[row["kind"]] * row["cents"])
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return made

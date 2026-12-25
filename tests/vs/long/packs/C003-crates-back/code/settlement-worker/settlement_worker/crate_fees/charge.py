"""The nightly run: a charge for every booking that has none yet."""
import logging

from settlement_worker.crate_fees import store

log = logging.getLogger("charge")
CENTS = 200


def collection_of(conn, row):
    """The ids of a booking and of those it came instead of."""
    found = [row["id"]]
    while row is not None and row["instead_of"]:
        found.append(row["instead_of"])
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (row["instead_of"],)).fetchone()
    return found


def due(conn, day):
    """The bookings of before day that have to be paid for."""
    charged = {row["booking"] for row in conn.execute("SELECT booking FROM charges")}
    rows = conn.execute("SELECT * FROM bookings WHERE made_on < ? AND state = 'booked' ORDER BY id", (day,)).fetchall()
    return [row for row in rows if not charged.intersection(collection_of(conn, row))]


def run(conn, day):
    """Returns the ids of the charges it made."""
    made = []
    with conn:
        for row in due(conn, day):
            ident = store.next_id(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["id"], row["order_no"], CENTS, day))
            log.info("charged charge=%s booking=%s order=%s cents=%d", ident, row["id"], row["order_no"], CENTS)
            made.append(ident)
    return made

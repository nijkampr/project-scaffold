"""Bookings, as the customer makes them."""
import logging

from checkout_api.crate_collects import store

log = logging.getLogger("book")


def book(conn, order_no, door, route, day, crates, at, instead_of=None):
    """Books a collection. Returns its id."""
    ident = store.next_id(conn, "bookings", "CB")
    with conn:
        conn.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, 'booked', ?, ?)",
                     (ident, order_no, door, route, day, crates, instead_of, at))
    log.info("booked booking=%s order=%s route=%s day=%s", ident, order_no, route, day)
    return ident


def move(conn, ident, day, route, at):
    """The same collection on another day: the booking is moved, and one that is made instead of it goes on. Returns the
    id of the new one."""
    row = conn.execute("SELECT * FROM bookings WHERE id = ? AND state = 'booked'", (ident,)).fetchone()
    if row is None:
        return None
    with conn:
        conn.execute("UPDATE bookings SET state = 'moved' WHERE id = ?", (ident,))
    log.info("moved booking=%s day=%s", ident, day)
    return book(conn, row["order_no"], row["door"], route, day, row["crates"], at, instead_of=ident)


def cancel(conn, ident):
    with conn:
        conn.execute("UPDATE bookings SET state = 'cancelled' WHERE id = ? AND state = 'booked'", (ident,))
    log.info("cancelled booking=%s", ident)

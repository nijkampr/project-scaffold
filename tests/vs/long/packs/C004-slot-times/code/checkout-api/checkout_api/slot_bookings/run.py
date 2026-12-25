"""Takes the requests of the shop's app off the list, in the order they came in."""
import logging

from checkout_api.slot_bookings import store

log = logging.getLogger("bookings")
PEAK = range(17, 21)


def price(rates, hour):
    """rates: {"peak": cents, "day": cents}."""
    return rates["peak" if hour in PEAK else "day"]


def book(conn, row, rates):
    seen = conn.execute("SELECT id FROM bookings WHERE order_no = ? AND state = 'booked'", (row["order_no"],)).fetchone()
    if seen:
        log.info("asked again request=%s booking=%s", row["request"], seen["id"])
        return
    ident = store.next_id(conn)
    cents = price(rates, row["hour"])
    conn.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?, 'booked', ?, ?)", (
        ident, row["order_no"], row["shop"], row["zone"], row["day"], row["hour"], cents, row["request"], row["at"]))
    log.info("booked booking=%s order=%s request=%s zone=%s day=%s hour=%d cents=%d", ident, row["order_no"],
             row["request"], row["zone"], row["day"], row["hour"], cents)


def move(conn, row, rates):
    """Another day or hour for the booking of an order. It keeps its id."""
    for found in conn.execute("SELECT id FROM bookings WHERE order_no = ? AND state = 'booked' ORDER BY id",
                              (row["order_no"],)).fetchall():
        cents = price(rates, row["hour"])
        conn.execute("UPDATE bookings SET day = ?, hour = ?, cents = ? WHERE id = ?",
                     (row["day"], row["hour"], cents, found["id"]))
        log.info("moved booking=%s day=%s hour=%d cents=%d", found["id"], row["day"], row["hour"], cents)


def cancel(conn, row, rates):
    for found in conn.execute("SELECT id FROM bookings WHERE order_no = ? AND state = 'booked' ORDER BY id",
                              (row["order_no"],)).fetchall():
        conn.execute("UPDATE bookings SET state = 'cancelled' WHERE id = ?", (found["id"],))
        log.info("cancelled booking=%s", found["id"])


KINDS = {"book": book, "move": move, "cancel": cancel}


def run(conn, rates):
    """Returns how many requests it took."""
    with conn:
        rows = conn.execute("SELECT * FROM requests WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        for row in rows:
            KINDS[row["kind"]](conn, row, rates)
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return len(rows)

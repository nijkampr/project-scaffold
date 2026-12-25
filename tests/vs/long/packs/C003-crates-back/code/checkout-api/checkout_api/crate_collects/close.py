"""The end of the day: whoever was not visited gets a voucher."""
import logging

from checkout_api.crate_collects import store

log = logging.getLogger("close")
CENTS = 500


def run(conn, day):
    """Closes the bookings of a day no driver has been to. Returns their ids."""
    rows = conn.execute("SELECT id FROM bookings WHERE day = ? AND state = 'booked' ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            ident = store.next_id(conn, "vouchers", "CV")
            conn.execute("UPDATE bookings SET state = 'missed' WHERE id = ?", (row["id"],))
            conn.execute("INSERT INTO vouchers VALUES (?, ?, ?, 'open', ?, 'close')", (ident, row["id"], CENTS, day))
            log.info("voucher given voucher=%s booking=%s cents=%d", ident, row["id"], CENTS)
    log.info("day closed day=%s not_visited=%d", day, len(rows))
    return [row["id"] for row in rows]

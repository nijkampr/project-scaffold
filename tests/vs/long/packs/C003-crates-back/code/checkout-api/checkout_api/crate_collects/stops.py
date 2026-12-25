"""The messages of the drivers' devices, one for each stop."""
import logging

log = logging.getLogger("stops")


def listed(conn, route, day):
    """The list of a driver, as his device shows it."""
    return conn.execute("SELECT * FROM bookings WHERE route = ? AND day = ? AND state NOT IN ('cancelled', 'moved') "
                        "ORDER BY door, id", (route, day)).fetchall()


def booking_of(conn, message):
    """The booking a message is about."""
    rows = listed(conn, message["route"], message["day"])
    return next((row for row in rows if row["door"] == message["door"]), None)


def take(conn, message):
    """message: msg, route, day, seq, door, result (done or nobody) and at. Returns the id of the booking, None for a
    message that was taken before or fits no booking."""
    if conn.execute("SELECT 1 FROM stops WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    log.info("stop taken msg=%s route=%s seq=%d door=%s result=%s", message["msg"], message["route"], message["seq"],
             message["door"], message["result"])
    booking = booking_of(conn, message)
    if booking is None:
        log.warning("no booking for msg=%s", message["msg"])
        return None
    with conn:
        conn.execute("INSERT INTO stops VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["msg"], message["route"], message["day"], message["seq"], booking["id"], message["result"], message["at"]))
        conn.execute("UPDATE bookings SET state = ? WHERE id = ?", (message["result"], booking["id"]))
    return booking["id"]

"""Counts the places of each hour from the messages of the bookings."""
import logging

from checkout_api.slot_places import store

log = logging.getLogger("places")


def hall_of(conn, zone):
    return conn.execute("SELECT hall FROM zones WHERE zone = ?", (zone,)).fetchone()["hall"]


def count(conn, hall, day, hour, step):
    conn.execute("INSERT OR IGNORE INTO taken VALUES (?, ?, ?, 0)", (hall, day, hour))
    conn.execute("UPDATE taken SET places = places + ? WHERE hall = ? AND day = ? AND hour = ?", (step, hall, day, hour))


def take(conn, message):
    hall = hall_of(conn, message["zone"])
    count(conn, hall, message["day"], message["hour"], 1)
    log.info("place taken booking=%s zone=%s hall=%s day=%s hour=%d", message["booking"], message["zone"], hall,
             message["day"], message["hour"])


def run(conn, day):
    """Returns how many messages it took."""
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        for row in rows:
            take(conn, row)
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return len(rows)

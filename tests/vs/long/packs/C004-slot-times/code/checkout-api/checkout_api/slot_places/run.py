"""Counts the places of each hour from the messages of the bookings."""
import logging

from checkout_api.slot_places import store

log = logging.getLogger("places")


def hall_of(conn, zone):
    return conn.execute("SELECT hall FROM zones WHERE zone = ?", (zone,)).fetchone()["hall"]


def note(conn, message):
    log.info("place %s booking=%s zone=%s hall=%s day=%s hour=%d", "taken" if message["kind"] == "take" else "given back",
             message["booking"], message["zone"], hall_of(conn, message["zone"]), message["day"], message["hour"])


def recount(conn, day):
    """The places of day and later, from all the messages there are, at the hall that drives the area now."""
    conn.execute("DELETE FROM taken WHERE day >= ?", (day,))
    conn.execute("INSERT INTO taken SELECT z.hall, m.day, m.hour, SUM(CASE m.kind WHEN 'take' THEN 1 ELSE -1 END) "
                 "FROM messages m JOIN zones z ON z.zone = m.zone WHERE m.day >= ? GROUP BY z.hall, m.day, m.hour", (day,))


def run(conn, day):
    """Returns how many messages it took."""
    with conn:
        rows = conn.execute("SELECT * FROM messages WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
        for row in rows:
            note(conn, row)
        recount(conn, day)
        if rows:
            store.move_position(conn, rows[-1]["seq"])
    return len(rows)

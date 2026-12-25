"""The nightly run: takes in what happened to the bookings and charges for the days that are over."""
import logging

from settlement_worker.slot_fees import store

log = logging.getLogger("fees")


def apply(conn, event):
    """How the booking stands: as the newest of its events says."""
    newest = conn.execute("SELECT * FROM events WHERE booking = ? ORDER BY at DESC, seq DESC LIMIT 1",
                          (event["booking"],)).fetchone()
    state = "cancelled" if newest["kind"] == "cancelled" else "booked"
    conn.execute("INSERT OR REPLACE INTO slots VALUES (?, ?, ?, ?, ?, ?, ?)", (
        newest["booking"], newest["order_no"], newest["shop"], newest["day"], newest["hour"], newest["cents"], state))


def take_in(conn):
    rows = conn.execute("SELECT * FROM events WHERE seq > ? ORDER BY seq", (store.position(conn),)).fetchall()
    for row in rows:
        apply(conn, row)
    if rows:
        store.move_position(conn, rows[-1]["seq"])


def due(conn, day):
    return conn.execute("SELECT * FROM slots WHERE day < ? AND state = 'booked' AND booking NOT IN "
                        "(SELECT booking FROM charges) ORDER BY booking", (day,)).fetchall()


def run(conn, day):
    """Returns the ids of the charges it made."""
    made = []
    with conn:
        take_in(conn)
        number = int(store.next_id(conn)[3:])
        for row in due(conn, day):
            ident = "SF-%d" % number
            number += 1
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["booking"], row["order_no"], row["shop"], row["cents"], day))
            log.info("charged charge=%s booking=%s order=%s cents=%d", ident, row["booking"], row["order_no"], row["cents"])
            made.append(ident)
    return made

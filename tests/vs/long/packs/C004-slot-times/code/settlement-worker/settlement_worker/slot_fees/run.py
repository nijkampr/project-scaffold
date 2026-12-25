"""The nightly run: takes in what happened to the bookings and charges for the days that are over."""
import logging

from settlement_worker.slot_fees import store

log = logging.getLogger("fees")


def apply(conn, event):
    state = "cancelled" if event["kind"] == "cancelled" else "booked"
    known = conn.execute("SELECT 1 FROM slots WHERE booking = ?", (event["booking"],)).fetchone()
    if known:
        conn.execute("UPDATE slots SET day = ?, hour = ?, cents = ?, state = ? WHERE booking = ?",
                     (event["day"], event["hour"], event["cents"], state, event["booking"]))
    elif event["kind"] == "booked":
        conn.execute("INSERT INTO slots VALUES (?, ?, ?, ?, ?, ?, ?)", (
            event["booking"], event["order_no"], event["shop"], event["day"], event["hour"], event["cents"], state))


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

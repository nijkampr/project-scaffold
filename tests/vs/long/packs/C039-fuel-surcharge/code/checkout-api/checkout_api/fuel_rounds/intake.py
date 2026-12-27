"""The closing message of a van, one for each round."""
import logging

log = logging.getLogger("intake")


def carrier_of(conn, plate):
    """The carrier a van drives for."""
    return conn.execute("SELECT carrier FROM vans WHERE plate = ?", (plate,)).fetchone()["carrier"]


def take(conn, message):
    """Keeps a round. Returns its id, or None for a message that was taken before.

    message: {msg, round, plate, hall, at, odo_km, gps_km}; odo_km is what the odometer of the van moved, gps_km what the
    handheld of the driver measured."""
    with conn:
        if conn.execute("SELECT 1 FROM rounds WHERE msg = ?", (message["msg"],)).fetchone():
            log.info("message seen before msg=%s", message["msg"])
            return None
        carrier = carrier_of(conn, message["plate"])
        km = message["odo_km"]
        conn.execute("INSERT INTO rounds (id, msg, day, hall, plate, carrier, km, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            message["round"], message["msg"], message["at"][:10], message["hall"], message["plate"], carrier, km,
            message["at"]))
    log.info("round taken round=%s msg=%s plate=%s carrier=%s hall=%s odo_km=%s gps_km=%s", message["round"], message["msg"],
             message["plate"], carrier, message["hall"], message["odo_km"], message["gps_km"])
    return message["round"]

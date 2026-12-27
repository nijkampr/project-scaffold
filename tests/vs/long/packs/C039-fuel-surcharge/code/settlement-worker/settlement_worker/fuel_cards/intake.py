"""A fill on a card of the company, as the card firm reports it."""
import logging

log = logging.getLogger("fills")


def carrier_of(conn, plate):
    """The carrier a van drives for."""
    return conn.execute("SELECT carrier FROM vans WHERE plate = ?", (plate,)).fetchone()["carrier"]


def take(conn, fill):
    """Keeps a fill. Returns its id, or None for one that is here already. fill: {id, plate, day, cents, millilitres}."""
    with conn:
        if conn.execute("SELECT 1 FROM fills WHERE id = ?", (fill["id"],)).fetchone():
            return None
        carrier = carrier_of(conn, fill["plate"])
        conn.execute("INSERT INTO fills VALUES (?, ?, ?, ?, ?, ?)", (
            fill["id"], fill["plate"], carrier, fill["day"], fill["cents"], fill["millilitres"]))
    log.info("fill taken fill=%s plate=%s carrier=%s day=%s cents=%d", fill["id"], fill["plate"], carrier, fill["day"],
             fill["cents"])
    return fill["id"]

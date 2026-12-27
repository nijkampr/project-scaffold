"""Takes the taps of the drivers' app. The first tap at a door is the arrival."""
import logging

log = logging.getLogger("arrivals")


def take(conn, message):
    """message: what the app sends and our server adds: msg, drop, tapped (the clock of the device), at (our clock) and
    what the device says about itself."""
    with conn:
        log.info("tap taken msg=%s drop=%s at=%s tapped=%s held=%d battery=%d", message["msg"], message["drop"],
                 message["at"], message["tapped"], message.get("held", 0), message.get("battery", 100))
        conn.execute("INSERT OR IGNORE INTO arrivals VALUES (?, ?, ?)",
                     (message["drop"], message["msg"], message["tapped"]))

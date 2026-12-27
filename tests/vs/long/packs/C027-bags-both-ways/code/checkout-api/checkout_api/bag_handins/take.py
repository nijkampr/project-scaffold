"""The messages of the drivers' handhelds."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """message: {msg, device, day, scan, order, customer, cool, at}. Says whether it is a hand-in that was not there yet."""
    if conn.execute("SELECT 1 FROM handins WHERE msg = ?", (message["msg"],)).fetchone():
        log.info("handin again msg=%s", message["msg"])
        return False
    log.info("handin taken msg=%s device=%s scan=%d order=%s cool=%d", message["msg"], message["device"], message["scan"],
             message["order"], message["cool"])
    with conn:
        conn.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["msg"], message["device"], message["order"], message["customer"], message["cool"], message["day"],
            message["at"]))
    return True

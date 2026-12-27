"""The torn bags the drivers scan."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """message: {msg, device, day, scan, order, at}. Says whether it is a torn bag that was not there yet."""
    if conn.execute("SELECT 1 FROM reports WHERE msg = ?", (message["msg"],)).fetchone():
        return False
    log.info("torn bag taken msg=%s device=%s scan=%d order=%s", message["msg"], message["device"], message["scan"],
             message["order"])
    with conn:
        conn.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?)", (
            message["msg"], message["device"], message["order"], message["day"], message["at"]))
    return True

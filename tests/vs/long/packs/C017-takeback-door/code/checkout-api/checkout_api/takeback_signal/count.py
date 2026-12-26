"""Counts what the handhelds send, from the same files as the intake."""
import logging

log = logging.getLogger("count")


def take(conn, message):
    """Returns True for a message that was counted."""
    if conn.execute("SELECT 1 FROM seen WHERE msg = ?", (message["msg"],)).fetchone():
        return False
    conn.execute("INSERT INTO seen VALUES (?)", (message["msg"],))
    conn.execute("INSERT INTO counts VALUES (?, ?, 1) ON CONFLICT (handheld, day) DO UPDATE SET sendings = sendings + 1",
                 (message["handheld"], message["day"]))
    log.info("sending counted msg=%s handheld=%s", message["msg"], message["handheld"])
    return True

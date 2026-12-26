"""The messages of the drivers' devices, one for each ring at a door."""
import logging

log = logging.getLogger("take")


def round_of(conn, message, stop):
    """The round a message was sent from."""
    row = conn.execute("SELECT id FROM rounds WHERE van = ? AND day = ?", (message["van"], message["at"][:10])).fetchone()
    return row["id"] if row else stop["round"]


def take(conn, message):
    """message: msg, van, stop, result (delivered or nobody) and at. Returns the round it was kept with, None for a message
    that was taken before or is about no stop."""
    if conn.execute("SELECT 1 FROM visits WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    log.info("visit taken msg=%s van=%s stop=%s result=%s rang=%s", message["msg"], message["van"], message["stop"],
             message["result"], message["at"])
    stop = conn.execute("SELECT * FROM stops WHERE id = ?", (message["stop"],)).fetchone()
    if stop is None:
        log.warning("no stop for msg=%s", message["msg"])
        return None
    round_id = round_of(conn, message, stop)
    with conn:
        conn.execute("INSERT INTO visits VALUES (?, ?, ?, ?, ?)",
                     (message["msg"], stop["id"], round_id, message["result"], message["at"]))
        conn.execute("UPDATE stops SET state = ? WHERE id = ?", (message["result"], stop["id"]))
    return round_id

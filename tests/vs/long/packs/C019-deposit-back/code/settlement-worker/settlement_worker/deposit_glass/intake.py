"""What the counting machines say about glass."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: {msg, depot, machine, sack, kind, count, at}. Keeps the glass for the recycler, each message once. Returns
    whether it is a new lot."""
    if message["kind"] != "glass":
        return False
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO lots VALUES (?, ?, ?, ?)",
                           (message["msg"], message["depot"], message["count"], message["at"])).rowcount
    if new:
        log.info("lot taken msg=%s depot=%s bottles=%d", message["msg"], message["depot"], message["count"])
    return bool(new)

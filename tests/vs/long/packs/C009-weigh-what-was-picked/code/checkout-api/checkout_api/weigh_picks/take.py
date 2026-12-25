"""A reading of a scale, as the picker's device sends it."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """message: msg, line, order, hall, scale, grams, at. Returns whether it is kept."""
    log.info("reading taken %s", " ".join("%s=%s" % pair for pair in sorted(message.items())))
    if message["grams"] <= 0:
        log.warning("reading without weight msg=%s", message["msg"])
        return False
    with conn:
        conn.execute("INSERT OR REPLACE INTO readings VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["msg"], message["line"], message["order"], message["hall"], message["scale"],
            message["grams"], message["at"]))
    return True

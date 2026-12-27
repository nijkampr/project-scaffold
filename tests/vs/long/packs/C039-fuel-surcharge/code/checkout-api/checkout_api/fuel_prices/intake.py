"""A price figure for a week, in thousandths of a euro a litre."""
import logging

log = logging.getLogger("prices")


def take(conn, message):
    """message: {week, milli}, week being the Monday. A later figure of the same week replaces the earlier one."""
    with conn:
        conn.execute("INSERT OR REPLACE INTO prices VALUES (?, ?, 'desk')", (message["week"], message["milli"]))
    log.info("price taken week=%s milli=%d source=desk", message["week"], message["milli"])
    return message["week"]

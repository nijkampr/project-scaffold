"""Takes the messages about windows as they come."""
import logging

log = logging.getLogger("windows")


def take(conn, message):
    """message: msg, drop, day, by (who set the hour), starts and ends as HH:MM, at. One that came before is ignored."""
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["msg"], message["drop"], message["day"], message["by"], message["starts"], message["ends"],
            message["at"])).rowcount
        if not new:
            return
        log.info("window message msg=%s drop=%s day=%s by=%s window=%s-%s", message["msg"], message["drop"],
                 message["day"], message["by"], message["starts"], message["ends"])
        if message["by"] != "planner":
            return
        conn.execute("INSERT OR REPLACE INTO windows VALUES (?, ?, ?, ?, ?)", (
            message["drop"], message["day"], message["starts"], message["ends"], message["msg"]))

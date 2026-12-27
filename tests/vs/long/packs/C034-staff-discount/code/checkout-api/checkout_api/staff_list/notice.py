"""A notice of HR: somebody joins or leaves."""
import logging

log = logging.getLogger("notice")


def take(conn, message):
    """message: {staff, kind, shop, at}. HR sends a leaver notice on somebody's last day, so the day it comes is that day."""
    day = message["at"][:10]
    with conn:
        if message["kind"] == "joins":
            conn.execute("INSERT OR IGNORE INTO staff VALUES (?, ?, 'active', NULL, ?)", (message["staff"], message["shop"], day))
        else:
            conn.execute("UPDATE staff SET state = 'left', last_day = ?, changed_on = ? WHERE id = ? AND state = 'active'",
                         (day, day, message["staff"]))
    log.info("notice taken %s", " ".join("%s=%s" % pair for pair in sorted(message.items())))

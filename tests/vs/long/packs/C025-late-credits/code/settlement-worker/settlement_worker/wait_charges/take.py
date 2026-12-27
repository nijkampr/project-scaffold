"""Takes the messages of the gates of the halls."""
import logging

log = logging.getLogger("gate")


def take(conn, message):
    """message: msg, route, day, hall, kind and at. kind: plan (the time the van is to leave), in (it is at the gate) and
    out (it left)."""
    with conn:
        log.info("gate message msg=%s kind=%s route=%s hall=%s day=%s at=%s", message["msg"], message["kind"],
                 message["route"], message["hall"], message["day"], message["at"])
        if message["kind"] == "plan":
            conn.execute("INSERT OR IGNORE INTO gate VALUES (?, ?, ?, ?, NULL)",
                         (message["route"], message["day"], message["hall"], message["at"]))
        elif message["kind"] == "out":
            conn.execute("UPDATE gate SET went = ? WHERE route = ? AND day = ?",
                         (message["at"], message["route"], message["day"]))

"""What the terminals at the gates and the desk send."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """A tap ({"type": "tap", "tap", "terminal", "badge", "name", "kind", "at"})."""
    log.info("message %s", " ".join("%s=%s" % (key, message[key]) for key in sorted(message)))
    with conn:
        conn.execute("INSERT INTO taps VALUES (?, ?, ?, ?, ?, ?, NULL)", (
            message["tap"], message["terminal"], message["badge"], message.get("name"), message["kind"], message["at"]))

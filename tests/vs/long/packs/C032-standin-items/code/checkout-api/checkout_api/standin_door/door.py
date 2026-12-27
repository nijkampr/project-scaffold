"""Takes what the driver app sends when a stand-in comes back."""
import logging

log = logging.getLogger("door")


def take(conn, message):
    """One message: msg, pick (the number of the stand-in on its sticker), order_no, packs, reason, at."""
    with conn:
        done = conn.execute("INSERT OR IGNORE INTO refusals (msg, pick, order_no, packs, reason, at) VALUES (?, ?, ?, ?, ?, ?)",
                            tuple(message[name] for name in ("msg", "pick", "order_no", "packs", "reason", "at"))).rowcount
    if done:
        log.info("handed back %s", " ".join("%s=%s" % (name, message[name]) for name in message))

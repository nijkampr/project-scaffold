"""What the counting machines of the depots send."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: {msg, depot, machine, sack, kind, count, at}, one for a sack. The line that counted in crates at Utrecht also
    sends per, the bottles in a crate. A message that comes again is taken once. Returns whether it is new."""
    log.info("message %s", " ".join("%s=%s" % pair for pair in sorted(message.items())))
    containers = message["count"] * message.get("per", 1)
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO counts VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (message["msg"], message["depot"], message["machine"], message["sack"], message["kind"],
                            containers, message["at"])).rowcount
    if new:
        log.info("count taken msg=%s depot=%s kind=%s containers=%d", message["msg"], message["depot"], message["kind"],
                 containers)
    return bool(new)

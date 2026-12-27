"""A change of the price list, as the tool of the buyers sends it."""
import logging

log = logging.getLogger("entry")

FIELDS = ("id", "sku", "name", "per", "cents", "multi", "multi_cents", "starts", "entered", "buyer", "state")


def take(conn, message):
    """Keeps a change. A message that comes twice is kept once. Returns whether it was new."""
    values = [message.get(name) for name in FIELDS]
    values[FIELDS.index("multi")] = message.get("multi") or 1
    values[FIELDS.index("state")] = message.get("state") or "ok"
    with conn:
        done = conn.execute("INSERT OR IGNORE INTO changes VALUES (%s)" % ", ".join("?" * len(FIELDS)), values)
    if done.rowcount:
        log.info("price entered change=%s sku=%s cents=%d multi=%d starts=%s buyer=%s", message["id"], message["sku"],
                 message["cents"], values[FIELDS.index("multi")], message["starts"], message["buyer"])
    return bool(done.rowcount)

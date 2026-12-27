"""Credit that comes off an order, when the customer asks for it at checkout."""
import logging

log = logging.getLogger("apply")


def apply(conn, message):
    """message: {"order", "account", "grant", "cents", "day", "ticked"}. A grant is used whole, and once."""
    if not message["ticked"]:
        log.debug("credit kept order=%s", message["order"])
        return 0
    with conn:
        added = conn.execute("INSERT OR IGNORE INTO spends VALUES (?, ?, ?, ?, ?)",
                             (message["order"], message["grant"], message["account"], message["cents"], message["day"])).rowcount
    if not added:
        return 0
    log.info("credit applied grant=%s order=%s account=%s cents=%d", message["grant"], message["order"], message["account"],
             message["cents"])
    return message["cents"]

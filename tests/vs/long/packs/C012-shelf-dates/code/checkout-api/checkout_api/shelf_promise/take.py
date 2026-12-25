"""A line of an order as the shop sends it, with what we promise for it."""
import logging

log = logging.getLogger("take")


def price(cents, marked, percent):
    """The price of a pack. A marked down pack is sold that much below the list price."""
    return cents * (100 - percent) // 100 if marked else cents


def take(conn, message, days, percent):
    """Writes one line. days: {group: days a pack has left at the door}. A line that is sent twice is written once."""
    if conn.execute("SELECT 1 FROM lines WHERE id = ?", (message["line"],)).fetchone():
        return False
    product = conn.execute("SELECT * FROM products WHERE product = ?", (message["product"],)).fetchone()
    grp, promise, marked = product["grp"], days[product["grp"]], 1 if message.get("marked") else 0
    unit = price(product["cents"], message.get("marked"), percent)
    with conn:
        conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            message["line"], message["order"], message["product"], grp, message["hall"], message["packs"], unit,
            unit * message["packs"], promise, marked, message.get("again"), message["day"]))
    log.info("line taken line=%s order=%s product=%s hall=%s packs=%d cents=%d again=%s", message["line"], message["order"],
             message["product"], message["hall"], message["packs"], unit * message["packs"], message.get("again") or "-")
    return True

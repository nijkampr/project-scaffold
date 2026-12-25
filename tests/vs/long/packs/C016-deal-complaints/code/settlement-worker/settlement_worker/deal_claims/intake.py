"""What the halls say they packed of goods with a deal."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: msg, order, sku, deal, units, shop, hall, day. One that comes again changes nothing."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO lines VALUES (?, ?, ?, ?, ?, ?)", (
            message["order"], message["sku"], message["deal"], message["units"], message["shop"], message["day"]))
    log.info("line taken msg=%s order=%s sku=%s units=%d hall=%s", message["msg"], message["order"], message["sku"],
             message["units"], message["hall"])

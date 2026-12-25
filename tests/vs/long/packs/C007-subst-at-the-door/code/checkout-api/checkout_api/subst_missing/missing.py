"""The messages about packs that are not in the bag."""
import logging

log = logging.getLogger("missing")


def take(conn, message):
    """message: msg, device, tap, order_no, line, packs and at. Returns the msg, None for one that was taken before."""
    if conn.execute("SELECT 1 FROM missing WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    log.info("missing reported msg=%s device=%s tap=%d order=%s line=%d packs=%d", message["msg"], message["device"],
             message["tap"], message["order_no"], message["line"], message["packs"])
    with conn:
        conn.execute("INSERT INTO missing (msg, order_no, line, packs, at) VALUES (?, ?, ?, ?, ?)", (
            message["msg"], message["order_no"], message["line"], message["packs"], message["at"]))
    return message["msg"]

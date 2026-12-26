"""The messages of the drivers' devices about what a customer hands back."""
import logging

log = logging.getLogger("door")


def take(conn, message):
    """message: msg, device, tap, order_no, line, packs and at. Returns the msg, None for one that was taken before."""
    if conn.execute("SELECT 1 FROM refusals WHERE device = ? AND tap = ?", (message["device"], message["tap"])).fetchone():
        return None
    log.info("refusal taken msg=%s device=%s tap=%d order=%s line=%d packs=%d", message["msg"], message["device"],
             message["tap"], message["order_no"], message["line"], message["packs"])
    with conn:
        conn.execute("INSERT INTO refusals (msg, device, tap, order_no, line, packs, at) VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["msg"], message["device"], message["tap"], message["order_no"], message["line"], message["packs"],
            message["at"]))
    return message["msg"]

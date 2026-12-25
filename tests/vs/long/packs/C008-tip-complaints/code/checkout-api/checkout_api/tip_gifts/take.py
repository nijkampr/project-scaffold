"""Takes what the app sends when a customer chooses a tip, changes it or takes it back."""
import logging

log = logging.getLogger("take")


def take(conn, message, most_cents):
    """message: {msg, order, cents, seq, tapped, at, app}. Returns False for one that changes nothing."""
    if conn.execute("SELECT 1 FROM messages WHERE msg = ?", (message["msg"],)).fetchone():
        return False
    if not 0 <= message["cents"] <= most_cents:
        log.warning("tip refused msg=%s order=%s cents=%d", message["msg"], message["order"], message["cents"])
        return False
    row = conn.execute("SELECT seq FROM gifts WHERE order_no = ?", (message["order"],)).fetchone()
    log.info("tip taken msg=%s order=%s cents=%d tapped=%s app=%s", message["msg"], message["order"], message["cents"],
             message["tapped"], message["app"])
    with conn:
        conn.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?)",
                     (message["msg"], message["order"], message["cents"], message["seq"], message["at"]))
        if row and message["seq"] <= row["seq"]:
            return False
        conn.execute("INSERT OR REPLACE INTO gifts VALUES (?, ?, ?, ?, ?)",
                     (message["order"], message["cents"], message["msg"], message["seq"], message["at"]))
    return True

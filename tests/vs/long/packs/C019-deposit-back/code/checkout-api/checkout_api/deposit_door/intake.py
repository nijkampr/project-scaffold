"""What the handheld of a driver sends at the door."""
import logging

from checkout_api.deposit_door import store

log = logging.getLogger("intake")


def take(conn, message):
    """message: {msg, device, order, card, kind, count, at} and, to take an entry off, {msg, void}. card is the account of
    who handed the empties over. Returns the id of the hand-in, None for a message that takes one off."""
    log.info("message %s", " ".join("%s=%s" % pair for pair in sorted(message.items())))
    with conn:
        if message.get("void"):
            conn.execute("UPDATE handins SET state = 'void' WHERE msg = ?", (message["void"],))
            return None
        had = conn.execute("SELECT id FROM handins WHERE msg = ?", (message["msg"],)).fetchone()
        if had:
            return had["id"]
        conn.execute("UPDATE handins SET state = 'void' WHERE order_no = ? AND kind = ? AND state = 'taken'",
                     (message["order"], message["kind"]))
        ident = store.next_id(conn)
        conn.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, 'taken', ?)",
                     (ident, message["msg"], message["order"], message["card"], message["kind"], message["count"],
                      message["at"]))
    log.info("hand-in taken handin=%s msg=%s order=%s kind=%s count=%d", ident, message["msg"], message["order"],
             message["kind"], message["count"])
    return ident

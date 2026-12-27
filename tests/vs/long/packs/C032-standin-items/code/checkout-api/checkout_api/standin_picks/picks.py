"""Takes what the handhelds send about stand-ins, and the customer's switch."""
import logging

log = logging.getLogger("picks")

COLUMNS = ("msg", "order_no", "line", "account", "shop", "hall", "article", "packs", "short", "cents_each", "sub_article",
           "sub_qty", "sub_cents", "at")


def switch(conn, message):
    """Keeps a turn of the customer's switch: account, allowed (True or False), at."""
    with conn:
        conn.execute("INSERT INTO switches (account, allowed, at) VALUES (?, ?, ?)",
                     (message["account"], int(message["allowed"]), message["at"]))
    log.info("switch taken account=%s allowed=%d at=%s", message["account"], int(message["allowed"]), message["at"])


def allowed(conn, account, at):
    """Whether the customer takes a stand-in for a line that was taken at that moment."""
    row = conn.execute("SELECT allowed FROM switches WHERE account = ? ORDER BY at DESC, rowid DESC LIMIT 1", (account,)).fetchone()
    return row is None or bool(row["allowed"])


def take(conn, message):
    """One message of a handheld. Returns whether the stand-in may go in. A message that comes twice counts once."""
    known = conn.execute("SELECT ok FROM picks WHERE msg = ?", (message["msg"],)).fetchone()
    if known:
        return bool(known["ok"])
    ok = allowed(conn, message["account"], message["at"])
    with conn:
        conn.execute("UPDATE picks SET state = 'replaced' WHERE order_no = ? AND line = ?",
                     (message["order_no"], message["line"]))
        conn.execute("INSERT INTO picks (%s, ok) VALUES (%s)" % (", ".join(COLUMNS), ", ".join("?" * (len(COLUMNS) + 1))),
                     [message.get(name, 0) for name in COLUMNS] + [int(ok)])
    log.info("stand-in taken %s ok=%d", " ".join("%s=%s" % (name, message[name]) for name in message), ok)
    return ok

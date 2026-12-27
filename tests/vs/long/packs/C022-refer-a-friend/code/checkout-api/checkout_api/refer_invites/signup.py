"""Somebody signs up with the code of a friend."""
import logging

log = logging.getLogger("signup")


def take(conn, message):
    """message: {"invite", "code", "friend", "postcode", "house", "day"}. Returns the state of the invitation."""
    owner = conn.execute("SELECT a.* FROM codes c JOIN accounts a ON a.id = c.account WHERE c.code = ?",
                         (message["code"],)).fetchone()
    if owner is None:
        return None
    with conn:
        known = conn.execute("SELECT * FROM accounts WHERE id = ?", (message["friend"],)).fetchone()
        state = "refused" if known and known["since"] < message["day"] else "open"
        if known is None:
            conn.execute("INSERT INTO accounts VALUES (?, ?, ?, ?)",
                         (message["friend"], message["postcode"], message["house"], message["day"]))
        conn.execute("INSERT OR IGNORE INTO invites VALUES (?, ?, ?, ?, ?, ?)",
                     (message["invite"], message["code"], owner["id"], message["friend"], message["day"], state))
    log.info("invite taken invite=%s code=%s inviter=%s friend=%s state=%s", message["invite"], message["code"],
             owner["id"], message["friend"], state)
    return state

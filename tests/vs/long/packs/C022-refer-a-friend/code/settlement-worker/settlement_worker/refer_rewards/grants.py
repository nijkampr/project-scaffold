"""A grant is the credit of one side of an invitation."""
import logging

log = logging.getLogger("run")


def give(conn, invite, order_no, day, amounts):
    """One grant for each side. Returns their ids."""
    made = []
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM grants").fetchone()[0]
    for side in ("inviter", "friend"):
        number += 1
        ident, cents = "GR-%d" % number, amounts["cents"]
        conn.execute("INSERT INTO grants VALUES (?, ?, ?, ?, ?, ?, ?, 'active')",
                     (ident, invite["id"], invite[side], side, cents, order_no, day))
        conn.execute("INSERT INTO notices VALUES (?, ?, ?)", (ident, invite[side], day))
        log.info("credit given grant=%s invite=%s account=%s cents=%d order=%s", ident, invite["id"], invite[side], cents,
                 order_no)
        made.append(ident)
    return made

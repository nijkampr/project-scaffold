"""The nightly run: credit for an order that was given back goes back with it."""
import logging

log = logging.getLogger("run")


def run(conn, grants, day):
    """grants: the store of the credit. Looks at the refunds of before day. Returns the ids of the grants it withdrew."""
    rows = conn.execute("SELECT id, order_no FROM refunds WHERE day < ? AND kind = 'order' ORDER BY id", (day,)).fetchall()
    gone = []
    for row in rows:
        for grant in grants.execute("SELECT id, invite FROM grants WHERE order_no = ? AND state = 'active' ORDER BY id",
                                    (row["order_no"],)).fetchall():
            grants.execute("UPDATE grants SET state = 'withdrawn' WHERE id = ?", (grant["id"],))
            conn.execute("INSERT OR REPLACE INTO taken VALUES (?, ?, ?)", (grant["id"], row["id"], day))
            log.info("credit taken back grant=%s invite=%s order=%s refund=%s", grant["id"], grant["invite"], row["order_no"],
                     row["id"])
            gone.append(grant["id"])
    grants.commit()
    conn.commit()
    return gone

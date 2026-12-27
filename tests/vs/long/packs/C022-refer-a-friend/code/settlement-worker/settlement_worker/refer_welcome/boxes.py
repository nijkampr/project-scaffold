"""The nightly run: a box of waffles for the one who invited, packed after the friend's first delivery."""
import logging

log = logging.getLogger("run")


def run(conn, orders, invites, day, depots):
    """orders: the store of the credit, which has the orders. Looks at the deliveries of before day since the run before."""
    row = conn.execute("SELECT value FROM position WHERE name = 'run'").fetchone()
    last = row["value"] if row else ""
    rows = orders.execute("SELECT * FROM orders WHERE state = 'delivered' AND delivered_at > ? AND delivered_at < ? "
                          "AND depot IN (%s) ORDER BY delivered_at, order_no" % ", ".join("?" * len(depots)),
                          (last, day) + tuple(depots)).fetchall()
    made = []
    with conn:
        for row in rows:
            invite = invites.execute("SELECT * FROM invites WHERE friend = ? AND state = 'open'", (row["account"],)).fetchone()
            if invite is None or conn.execute("SELECT 1 FROM gifts WHERE invite = ?", (invite["id"],)).fetchone():
                continue
            ident = "GF-%d" % (conn.execute("SELECT COUNT(*) FROM gifts").fetchone()[0] + 1001)
            conn.execute("INSERT INTO gifts VALUES (?, ?, ?, ?, ?)", (ident, invite["id"], invite["inviter"], row["order_no"], day))
            log.info("box to pack gift=%s invite=%s order=%s", ident, invite["id"], row["order_no"])
            made.append(ident)
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('run', ?)", (rows[-1]["delivered_at"],))
    return made

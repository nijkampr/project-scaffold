"""A claim for each recall the halls are done counting."""
import logging

log = logging.getLogger("claim")


def make(conn, day):
    """Returns the ids of the claims it made."""
    made = []
    with conn:
        rows = conn.execute("SELECT r.*, a.cost_cents, a.per_case FROM recalls r JOIN articles a USING (article) "
                            "WHERE r.counted = 1 AND NOT EXISTS (SELECT 1 FROM claims c WHERE c.supplier = r.supplier "
                            "AND c.number = r.number) ORDER BY r.supplier, r.number").fetchall()
        for row in rows:
            packs = 0
            for count in conn.execute("SELECT * FROM counts WHERE supplier = ? AND number = ?",
                                      (row["supplier"], row["number"])).fetchall():
                packs += count["qty"] * row["per_case"]
            if not packs:
                continue
            ident = "CL-%d" % (conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0] + 1001)
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)", (
                ident, row["supplier"], row["number"], packs, packs * row["cost_cents"], day))
            log.info("claim made claim=%s supplier=%s number=%s packs=%d cents=%d", ident, row["supplier"],
                     row["number"], packs, packs * row["cost_cents"])
            made.append(ident)
    return made

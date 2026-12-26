"""An entry for each pack a driver brought back that has none."""
import logging

log = logging.getLogger("book")


def run(conn, day):
    """Books what was taken back before day. Returns how many entries."""
    with conn:
        rows = conn.execute("SELECT t.*, a.cost_cents FROM taken t JOIN articles a USING (article) WHERE t.at < ? AND "
                            "t.id NOT IN (SELECT taken FROM entries) ORDER BY t.at, t.id", (day,)).fetchall()
        for row in rows:
            packs = row["qty"]
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)",
                         (row["id"], row["article"], packs, packs * row["cost_cents"], day))
            log.info("doorstep booked taken=%s article=%s packs=%d cents=%d", row["id"], row["article"], packs,
                     packs * row["cost_cents"])
    return len(rows)

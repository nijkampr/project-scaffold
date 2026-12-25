"""An entry for each count of a hall that has none."""
import logging

from ledger_service.recall_writeoffs import store

log = logging.getLogger("book")


def run(conn, day):
    """Books the counts from before day. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT c.*, a.cost_cents, a.per_case FROM counts c JOIN articles a USING (article) WHERE "
                            "c.at < ? AND c.id NOT IN (SELECT count_id FROM entries) ORDER BY c.at, c.id",
                            (day,)).fetchall()
        for row in rows:
            packs = row["qty"] * row["per_case"]
            ident = store.next_id(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                ident, row["id"], row["hall"], row["article"], packs, packs * row["cost_cents"], day))
            log.info("write off booked entry=%s count=%s hall=%s article=%s packs=%d cents=%d", ident, row["id"],
                     row["hall"], row["article"], packs, packs * row["cost_cents"])
            made.append(ident)
    return made

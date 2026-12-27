"""The nightly run: a notice for each removal that has none, and what is queued goes out."""
import logging

from settlement_worker.quota_notices import store

log = logging.getLogger("notices")


def queue(conn, order_no, kind, ref, day):
    ident = store.next_id(conn)
    conn.execute("INSERT INTO notices VALUES (?, ?, ?, ?, 'queued', ?)", (ident, order_no, kind, ref, day))
    log.info("notice queued notice=%s order=%s kind=%s ref=%s", ident, order_no, kind, ref)
    return ident


def run(conn, day):
    """Queues a notice for what came off or went back before a day and sends what is queued. Returns the ids sent."""
    rows = conn.execute("SELECT * FROM facts WHERE day < ? AND removal NOT IN (SELECT ref FROM notices WHERE ref IS NOT NULL) "
                        "ORDER BY removal", (day,)).fetchall()
    with conn:
        for row in rows:
            queue(conn, row["order_no"], "taken" if row["units"] > 0 else "back", row["removal"], day)
    waiting = conn.execute("SELECT id, order_no FROM notices WHERE state = 'queued' ORDER BY id").fetchall()
    with conn:
        for row in waiting:
            conn.execute("UPDATE notices SET state = 'sent', day = ? WHERE id = ?", (day, row["id"]))
            log.info("notice sent notice=%s order=%s", row["id"], row["order_no"])
    return [row["id"] for row in waiting]

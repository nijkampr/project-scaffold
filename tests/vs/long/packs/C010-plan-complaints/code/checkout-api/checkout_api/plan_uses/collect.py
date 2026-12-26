"""The delivery fees go to the bank."""
import logging

log = logging.getLogger("collect")


def run(conn, day):
    """The open fees of the days before. Returns (how many, cents)."""
    with conn:
        rows = conn.execute("SELECT drop_id, cents FROM uses WHERE state = 'open' AND day < ?", (day,)).fetchall()
        conn.executemany("UPDATE uses SET state = 'collected' WHERE drop_id = ?", [(r["drop_id"],) for r in rows])
    log.info("fees collected fees=%d cents=%d", len(rows), sum(r["cents"] for r in rows))
    return len(rows), sum(r["cents"] for r in rows)

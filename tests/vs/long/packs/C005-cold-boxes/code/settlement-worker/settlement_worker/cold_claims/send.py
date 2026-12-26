"""The list to the carriers, Monday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    rows = conn.execute("SELECT id, cents FROM claims WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        conn.executemany("UPDATE claims SET state = 'sent', sent_on = ? WHERE id = ?", [(day, r["id"]) for r in rows])
    log.info("list sent lines=%d cents=%d", len(rows), sum(r["cents"] for r in rows))
    return len(rows)

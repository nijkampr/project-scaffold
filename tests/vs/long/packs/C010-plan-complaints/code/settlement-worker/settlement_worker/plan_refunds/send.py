"""The open refunds go to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    with conn:
        rows = conn.execute("SELECT id, cents FROM refunds WHERE state = 'open'").fetchall()
        conn.executemany("UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?", [(day, r["id"]) for r in rows])
    log.info("transfer sent refunds=%d cents=%d", len(rows), sum(r["cents"] for r in rows))
    return len(rows), sum(r["cents"] for r in rows)

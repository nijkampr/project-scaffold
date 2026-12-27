"""The transfer: the open refunds go to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends what is open. Returns (number of refunds, cents)."""
    rows = conn.execute("SELECT id, cents FROM refunds WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        conn.executemany("UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?", [(day, r["id"]) for r in rows])
    log.info("transfer sent refunds=%d cents=%d", len(rows), sum(r["cents"] for r in rows))
    return len(rows), sum(r["cents"] for r in rows)

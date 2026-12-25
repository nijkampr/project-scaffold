"""The transfers of a Tuesday and a Thursday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open refund. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM refunds WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent refunds=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

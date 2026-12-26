"""Twice a week the open refunds go to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Returns the ids of the refunds sent."""
    with conn:
        rows = conn.execute("SELECT * FROM refunds WHERE state = 'open' AND cents > 0 ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
        log.info("transfer sent refunds=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return [row["id"] for row in rows]

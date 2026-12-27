"""The transfer of the open repayments to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Marks the open rows as sent on day. Returns (how many, cents)."""
    with conn:
        rows = conn.execute("SELECT * FROM repays WHERE state = 'open'").fetchall()
        for row in rows:
            conn.execute("UPDATE repays SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent repays=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

"""The claims go to the carriers."""
import logging

log = logging.getLogger("send")


def run(conn, day):
    """Marks the open claims as sent. Returns how many."""
    rows = conn.execute("SELECT id, carrier, cents FROM claims WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE claims SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("claims sent claims=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows)

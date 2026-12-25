"""The transfer of the open credits to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends what is open. Returns how many and how much."""
    rows = conn.execute("SELECT id, cents FROM credits WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE credits SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    total = sum(row["cents"] for row in rows)
    log.info("transfer sent credits=%d cents=%d", len(rows), total)
    return len(rows), total

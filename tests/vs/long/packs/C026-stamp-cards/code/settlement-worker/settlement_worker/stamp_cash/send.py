"""The money run to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    with conn:
        rows = conn.execute("SELECT * FROM payments WHERE state = 'open' AND day <= ? ORDER BY id", (day,)).fetchall()
        for row in rows:
            conn.execute("UPDATE payments SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    cents = sum(row["cents"] for row in rows)
    log.info("money run sent payments=%d cents=%d", len(rows), cents)
    return len(rows), cents

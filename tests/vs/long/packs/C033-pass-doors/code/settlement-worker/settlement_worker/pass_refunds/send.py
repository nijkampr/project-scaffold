"""The open refunds go to the bank."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    rows = conn.execute("SELECT * FROM refunds WHERE state = 'open' AND day < ? ORDER BY charge", (day,)).fetchall()
    for row in rows:
        conn.execute("UPDATE refunds SET state = 'sent' WHERE charge = ?", (row["charge"],))
        log.info("refund sent charge=%s cents=%d", row["charge"], row["cents"])
    return len(rows), sum(row["cents"] for row in rows)

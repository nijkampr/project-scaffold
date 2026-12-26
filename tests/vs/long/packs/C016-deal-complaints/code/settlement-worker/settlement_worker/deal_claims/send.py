"""The claims that go to the suppliers."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends what is open. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM claims WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE claims SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    return len(rows), sum(row["cents"] for row in rows)

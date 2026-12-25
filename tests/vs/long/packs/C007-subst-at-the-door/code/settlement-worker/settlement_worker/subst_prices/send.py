"""The transfers of a Monday and a Wednesday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open difference. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM differences WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE differences SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent differences=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

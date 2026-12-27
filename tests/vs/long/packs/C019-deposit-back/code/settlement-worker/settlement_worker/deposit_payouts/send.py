"""The transfers of a Monday and a Thursday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open payout. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM payouts WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE payouts SET state = 'sent', paid_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent payouts=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

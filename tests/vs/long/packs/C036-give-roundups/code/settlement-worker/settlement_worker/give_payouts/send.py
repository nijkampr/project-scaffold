"""The transfers of a Wednesday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open payout. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM payouts WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE payouts SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
            log.info("payout sent payout=%s charity=%s cents=%d", row["id"], row["charity"], row["cents"])
    return len(rows), sum(row["cents"] for row in rows)

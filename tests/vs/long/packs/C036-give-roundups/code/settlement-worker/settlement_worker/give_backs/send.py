"""The transfers of a Tuesday and a Thursday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open give-back. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM backs WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE backs SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
            log.info("back sent back=%s order=%s cents=%d", row["id"], row["order_no"], row["cents"])
    return len(rows), sum(row["cents"] for row in rows)

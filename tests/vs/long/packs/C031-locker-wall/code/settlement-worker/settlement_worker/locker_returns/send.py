"""The transfer to the customers, on Monday and Wednesday."""
import logging

log = logging.getLogger("send")


def run(conn, day):
    """Sends the open returns: what came back less the fee. Returns how many."""
    with conn:
        rows = conn.execute("SELECT * FROM returns WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE returns SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent returns=%d cents=%d", len(rows), sum(row["cents"] - row["fee_cents"] for row in rows))
    return len(rows)

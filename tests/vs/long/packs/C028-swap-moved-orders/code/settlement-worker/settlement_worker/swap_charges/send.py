"""The Monday run: what is open goes to the bank."""
import logging

log = logging.getLogger("swap_charges")


def send(conn, day):
    """Marks the open charges as sent. Returns (how many, their cents)."""
    rows = conn.execute("SELECT * FROM charges WHERE state = 'open' AND made_on <= ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE charges SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("debits sent charges=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

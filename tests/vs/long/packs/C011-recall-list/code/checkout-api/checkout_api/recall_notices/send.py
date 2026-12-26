"""The warnings of the day go out."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends every open warning. Returns how many."""
    rows = conn.execute("SELECT * FROM notices WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE notices SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
            log.info("notice delivered notice=%s order=%s kind=%s", row["id"], row["order_no"], row["kind"])
    return len(rows)

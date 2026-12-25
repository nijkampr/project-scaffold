"""On Monday the open claims go out."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Returns the ids of the claims sent."""
    with conn:
        rows = conn.execute("SELECT * FROM claims WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE claims SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
            log.info("claim sent claim=%s name=%s cents=%d", row["id"], row["name"], row["cents"])
    return [row["id"] for row in rows]

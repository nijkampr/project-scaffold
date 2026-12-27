"""The statements that are open go to the bank, at 09:00 on Monday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Marks the open statements sent. Returns their ids."""
    with conn:
        rows = conn.execute("SELECT id, cents FROM statements WHERE state = 'open' ORDER BY id").fetchall()
        for row in rows:
            conn.execute("UPDATE statements SET state = 'sent' WHERE id = ?", (row["id"],))
            log.info("statement sent statement=%s cents=%d day=%s", row["id"], row["cents"], day)
    return [row["id"] for row in rows]

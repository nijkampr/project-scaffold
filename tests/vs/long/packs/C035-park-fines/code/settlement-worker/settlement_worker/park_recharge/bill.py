"""Monday morning: the open charges go on the statement of each carrier."""
import logging

log = logging.getLogger("bill")


def run(conn, day):
    """Bills what was made up to the day. Returns the ids."""
    rows = conn.execute("SELECT * FROM charges WHERE state = 'open' AND made_on <= ? ORDER BY carrier, id", (day,)).fetchall()
    for row in rows:
        conn.execute("UPDATE charges SET state = 'billed', billed_on = ? WHERE id = ?", (day, row["id"]))
        log.info("charge billed charge=%s carrier=%s", row["id"], row["carrier"])
    conn.commit()
    return [row["id"] for row in rows]

"""The collections of a Monday and a Thursday."""
import logging

log = logging.getLogger("collect")


def collect(conn, day):
    """Takes every open charge with the next payment. Returns (how many, cents)."""
    rows = conn.execute("SELECT * FROM charges WHERE state = 'open' AND day < ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE charges SET state = 'collected', collected_on = ? WHERE id = ?", (day, row["id"]))
    log.info("charges collected charges=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    return len(rows), sum(row["cents"] for row in rows)

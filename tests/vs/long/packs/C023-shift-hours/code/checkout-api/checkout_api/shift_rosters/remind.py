"""The evening run: tells each driver when to be there the next day."""
import logging

log = logging.getLogger("remind")


def run(conn, day):
    """A reminder for each roster of day that has none. Returns how many."""
    rows = conn.execute("SELECT * FROM rosters WHERE day = ? AND id NOT IN (SELECT roster FROM reminders) ORDER BY id",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO reminders VALUES (?, ?)", (row["id"], day))
            log.info("reminder sent roster=%s driver=%s start=%s", row["id"], row["driver"], row["start"])
    return len(rows)

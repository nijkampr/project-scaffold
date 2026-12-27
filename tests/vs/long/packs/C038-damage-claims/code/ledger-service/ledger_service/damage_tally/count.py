"""The nightly count. The tally is a running total on purpose: it goes on where the last night stopped."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Adds the lines that came in since the last run. Returns how many."""
    row = conn.execute("SELECT value FROM position WHERE name = 'tally'").fetchone()
    last = row["value"] if row else 0
    rows = conn.execute("SELECT * FROM pieces WHERE seq > ? AND day <= ? ORDER BY seq", (last, day)).fetchall()
    with conn:
        for line in rows:
            conn.execute("INSERT OR IGNORE INTO tallies VALUES (?, 0, ?)", (line["carrier"], line["day"]))
            conn.execute("UPDATE tallies SET pieces = pieces + ? WHERE carrier = ?", (line["pieces"], line["carrier"]))
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('tally', ?)", (rows[-1]["seq"],))
    log.info("tally counted day=%s lines=%d", day, len(rows))
    return len(rows)

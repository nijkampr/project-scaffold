"""The nightly count of what each deal moved."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Adds the moves of before day that are not in the tallies yet. Returns how many."""
    row = conn.execute("SELECT value FROM position WHERE name = 'count'").fetchone()
    last = row["value"] if row else 0
    rows = conn.execute("SELECT * FROM moves WHERE seq > ? AND at < ? ORDER BY seq", (last, day)).fetchall()
    with conn:
        for move in rows:
            conn.execute("INSERT INTO tallies VALUES (?, ?, ?) ON CONFLICT (day, deal) DO UPDATE SET units = units + "
                         "excluded.units", (move["at"][:10], move["deal"], move["units"]))
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('count', ?)", (rows[-1]["seq"],))
    log.info("counted moves=%d", len(rows))
    return len(rows)

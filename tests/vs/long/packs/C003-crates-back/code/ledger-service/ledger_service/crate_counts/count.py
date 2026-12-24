"""The count of the day: the crates that came back, per size."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Adds up the movements since the last run as the count of day. Returns {size: crates}."""
    row = conn.execute("SELECT value FROM position WHERE name = 'count'").fetchone()
    last = row["value"] if row else 0
    rows = conn.execute("SELECT * FROM movements WHERE seq > ? ORDER BY seq", (last,)).fetchall()
    counts = {}
    for row in rows:
        counts[row["size"]] = counts.get(row["size"], 0) + row["crates"]
    with conn:
        for size, crates in sorted(counts.items()):
            conn.execute("INSERT INTO counts VALUES (?, ?, ?) ON CONFLICT (day, size) DO UPDATE SET "
                         "crates = crates + excluded.crates", (day, size, crates))
            log.info("counted size=%s crates=%d", size, crates)
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('count', ?)", (rows[-1]["seq"],))
    return counts

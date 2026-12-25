"""The figures of a day."""
import logging

log = logging.getLogger("figures")


def run(conn, day):
    """Counts the lines of each hall and day before day that has no figure yet."""
    rows = conn.execute("SELECT substr(at, 1, 10) AS day, hall, COUNT(line) AS n FROM lines WHERE at < ? "
                        "GROUP BY 1, hall ORDER BY 1, hall", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR IGNORE INTO figures VALUES (?, ?, ?)", (row["day"], row["hall"], row["n"]))
    log.info("figures done rows=%d", len(rows))
    return len(rows)

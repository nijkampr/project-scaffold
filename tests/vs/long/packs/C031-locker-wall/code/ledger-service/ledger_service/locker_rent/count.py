"""The nightly count: what each supplier will bill for a day."""
import logging

log = logging.getLogger("count")
CENTS = 2  # for each message of a wall


def run(conn, day):
    """Counts the movements of the days before day that have no row. Returns how many rows it wrote."""
    rows = conn.execute(
        "SELECT supplier, substr(at, 1, 10) AS on_day, COUNT(*) AS many FROM movements WHERE substr(at, 1, 10) < ? "
        "GROUP BY supplier, on_day ORDER BY supplier, on_day", (day,)).fetchall()
    made = 0
    with conn:
        for row in rows:
            cursor = conn.execute("INSERT OR IGNORE INTO costs VALUES (?, ?, ?, ?)",
                                  (row["supplier"], row["on_day"], row["many"], row["many"] * CENTS))
            if cursor.rowcount:
                made += 1
                log.info("cost counted supplier=%s day=%s movements=%d", row["supplier"], row["on_day"], row["many"])
    return made

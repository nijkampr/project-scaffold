"""The litres of each van, month by month."""
import logging

log = logging.getLogger("count")


def count(conn, day):
    """Adds up the fills before a day. Returns the (plate, month) of the totals."""
    with conn:
        rows = conn.execute("SELECT plate, SUBSTR(day, 1, 7) AS month, SUM(millilitres) AS total FROM fills WHERE day < ? "
                            "GROUP BY plate, month ORDER BY plate, month", (day,)).fetchall()
        for row in rows:
            conn.execute("INSERT OR REPLACE INTO totals VALUES (?, ?, ?)", (row["plate"], row["month"], row["total"]))
    log.info("counted vans=%d", len(rows))
    return [(row["plate"], row["month"]) for row in rows]

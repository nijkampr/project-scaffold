"""The slips of a Monday."""
import datetime as dt
import logging

log = logging.getLogger("write")


def write(conn, lines, day):
    """A slip for each driver with lines for work of the seven days before day. Returns how many."""
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    rows = lines.execute("SELECT driver, SUM(minutes) AS minutes, SUM(cents) AS cents FROM lines WHERE day >= ? AND day < ? "
                         "GROUP BY driver ORDER BY driver", (start, day)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR IGNORE INTO slips VALUES (?, ?, ?, ?, ?)",
                         (row["driver"], start, row["minutes"], row["cents"], day))
    log.info("slips sent week=%s drivers=%d", start, len(rows))
    return len(rows)

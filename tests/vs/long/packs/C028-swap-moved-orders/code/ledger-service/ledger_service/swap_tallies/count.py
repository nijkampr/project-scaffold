"""The count of a day."""
import logging
import sqlite3

log = logging.getLogger("swap_tallies")


def count(conn, orders_path, day):
    """Counts the changes taken on day by the first four digits of the new postcode. Returns {district: changes}."""
    orders = sqlite3.connect(orders_path)
    rows = orders.execute("SELECT substr(door, 1, 4), COUNT(*) FROM moves WHERE substr(taken_at, 1, 10) = ? GROUP BY 1 ORDER BY 1",
                          (day,)).fetchall()
    orders.close()
    with conn:
        for district, changes in rows:
            conn.execute("INSERT OR REPLACE INTO tallies VALUES (?, ?, ?)", (day, district, changes))
            log.info("counted district=%s changes=%d", district, changes)
    return dict(rows)

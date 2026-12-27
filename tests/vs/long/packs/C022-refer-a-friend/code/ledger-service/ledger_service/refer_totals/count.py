"""The nightly count of what came in, for the depots."""
import logging

log = logging.getLogger("count")


def run(conn, orders, day):
    """orders: the store that has the deliveries. Counts those that came in since the count before, on the day before day."""
    row = conn.execute("SELECT value FROM position WHERE name = 'count'").fetchone()
    last = row["value"] if row else 0
    rows = orders.execute("SELECT depot, seq FROM orders WHERE seq > ? ORDER BY seq", (last,)).fetchall()
    found = {}
    for one in rows:
        found[one["depot"]] = found.get(one["depot"], 0) + 1
    with conn:
        for depot, many in sorted(found.items()):
            conn.execute("INSERT OR IGNORE INTO totals VALUES (?, ?, 0)", (day, depot))
            conn.execute("UPDATE totals SET deliveries = deliveries + ? WHERE day = ? AND depot = ?", (many, day, depot))
            log.info("counted depot=%s deliveries=%d", depot, many)
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('count', ?)", (rows[-1]["seq"],))
    return found

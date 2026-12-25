"""The nightly count: the distance of each round, once."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts the rounds read on or before day that are not counted. Returns how many."""
    rows = conn.execute("SELECT round, km, substr(at, 1, 10) AS day FROM readings WHERE source = 'van' AND substr(at, 1, 10) "
                        "<= ? AND round NOT IN (SELECT round FROM driven) ORDER BY at, id", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR IGNORE INTO driven VALUES (?, ?, ?)", (row["round"], row["day"], row["km"]))
    count = len({row["round"] for row in rows})
    log.info("counted day=%s rounds=%d", day, count)
    return count

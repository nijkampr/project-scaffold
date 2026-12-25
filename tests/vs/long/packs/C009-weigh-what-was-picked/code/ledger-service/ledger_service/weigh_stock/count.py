"""The nightly count: what left each hall since the count before."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Adds the movements that are not counted to the count of a day. Returns {hall: grams} of what was added."""
    row = conn.execute("SELECT value FROM position WHERE name = 'count'").fetchone()
    last = row["value"] if row else 0
    found = conn.execute("SELECT hall, SUM(grams) AS grams, MAX(seq) AS seq FROM movements WHERE seq > ? GROUP BY hall "
                         "ORDER BY hall", (last,)).fetchall()
    with conn:
        for one in found:
            conn.execute("INSERT INTO counts VALUES (?, ?, ?) ON CONFLICT (day, hall) DO UPDATE SET grams = grams + "
                         "excluded.grams", (day, one["hall"], one["grams"]))
            log.info("counted day=%s hall=%s grams=%d", day, one["hall"], one["grams"])
        if found:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('count', ?)", (max(one["seq"] for one in found),))
    return {one["hall"]: one["grams"] for one in found}

"""The nightly count of the handovers."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Adds what came in since the last run, up to day. Returns how many."""
    row = conn.execute("SELECT value FROM position WHERE name = 'count'").fetchone()
    last = row["value"] if row else 0
    rows = conn.execute("SELECT * FROM arrivals WHERE seq > ? AND substr(at, 1, 10) <= ? ORDER BY seq",
                        (last, day)).fetchall()
    found = {}
    for one in rows:
        found[one["at"][:10]] = found.get(one["at"][:10], 0) + 1
    with conn:
        for on, many in sorted(found.items()):
            conn.execute("INSERT OR IGNORE INTO counts VALUES (?, 0)", (on,))
            conn.execute("UPDATE counts SET handovers = handovers + ? WHERE day = ?", (many, on))
            log.info("counted day=%s handovers=%d", on, many)
        if rows:
            conn.execute("INSERT OR REPLACE INTO position VALUES ('count', ?)", (rows[-1]["seq"],))
    return len(rows)

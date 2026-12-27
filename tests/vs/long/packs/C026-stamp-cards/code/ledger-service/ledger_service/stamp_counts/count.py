"""At the end of a day: how many stamps came in."""
import logging

log = logging.getLogger("count")


def run(conn, day):
    """Counts what came in on day, once. Returns the number."""
    with conn:
        found = conn.execute("SELECT COALESCE(SUM(stamps), 0) FROM movements WHERE substr(at, 1, 10) = ?", (day,)).fetchone()[0]
        conn.execute("INSERT OR IGNORE INTO counts VALUES (?, ?)", (day, found))
    log.info("counted day=%s stamps=%d", day, found)
    return found

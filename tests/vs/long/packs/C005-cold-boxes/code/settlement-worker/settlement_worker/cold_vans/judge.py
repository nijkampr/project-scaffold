"""At night: which vans need the fitter."""
import logging

log = logging.getLogger("judge")
ALLOWED = 30  # minutes above the limit in a day


def minutes(conn, van, day, limit):
    """A reading a minute, so the minutes above the limit are the readings above it."""
    return conn.execute("SELECT COUNT(*) FROM readings WHERE van = ? AND substr(at, 1, 10) = ? AND temp > ?",
                        (van, day, limit)).fetchone()[0]


def run(conn, day, limit):
    made = []
    vans = [r[0] for r in conn.execute("SELECT DISTINCT van FROM readings WHERE substr(at, 1, 10) = ? ORDER BY van", (day,))]
    with conn:
        for van in vans:
            many = minutes(conn, van, day, limit)
            if many > ALLOWED:
                conn.execute("INSERT OR IGNORE INTO flags VALUES (?, ?, ?)", (van, day, many))
                made.append(van)
                log.info("van flagged van=%s minutes=%d", van, many)
    log.info("vans judged day=%s vans=%d flagged=%d", day, len(vans), len(made))
    return made

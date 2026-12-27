"""The nightly run: the minutes of each driver on each day."""
import datetime as dt
import logging

log = logging.getLogger("count")


def put(conn, driver, day, minutes):
    """The minutes of a day, all of them: what was there for the day is replaced."""
    conn.execute("INSERT OR REPLACE INTO totals VALUES (?, ?, ?)", (driver, day, minutes))


def run(conn, stints, day):
    """A total for each driver and day with stints that ended before day and no total yet. Returns how many."""
    read = lambda at: dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ")
    found = {}
    for row in stints.execute("SELECT * FROM stints WHERE state = 'ok' AND end < ? ORDER BY driver, day", (day,)):
        key = (row["driver"], row["day"])
        found[key] = found.get(key, 0) + int((read(row["end"]) - read(row["start"])).total_seconds()) // 60
    made = 0
    with conn:
        for (driver, worked), minutes in sorted(found.items()):
            if conn.execute("SELECT 1 FROM totals WHERE driver = ? AND day = ?", (driver, worked)).fetchone():
                continue
            put(conn, driver, worked, minutes)
            log.info("total made driver=%s day=%s minutes=%d", driver, worked, minutes)
            made += 1
    log.info("count finished day=%s totals=%d", day, made)
    return made

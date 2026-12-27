"""The nightly run: a line for every driver and day that has none."""
import datetime as dt
import logging

from settlement_worker.shift_pay import store

log = logging.getLogger("run")


def minutes_of(start, end):
    read = lambda at: dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ")
    return int((read(end) - read(start)).total_seconds()) // 60


def paid_minutes(worked):
    """What is paid of the minutes somebody was in: half an hour off on more than six hours, then whole quarters."""
    if worked > 360:
        worked -= 30
    return worked - worked % 15


def has_line(conn, driver, start, end):
    """Whether the time was paid already, by a transfer or from petty cash."""
    return any(conn.execute("SELECT 1 FROM %s WHERE driver = ? AND from_at < ? AND to_at > ?" % table,
                            (driver, end, start)).fetchone() for table in ("lines", "by_hand"))


def rate_of(conn, carrier, day):
    return conn.execute("SELECT cents_hour FROM rates WHERE carrier = ?",
                        (carrier,)).fetchone()["cents_hour"]


def run(conn, stints, day, config):
    """The lines of the days before day. Returns the ids of the lines it made."""
    made = []
    rows = stints.execute("SELECT s.*, d.carrier FROM stints s JOIN drivers d ON d.id = s.driver WHERE s.state = 'ok' "
                          "AND s.end < ? ORDER BY s.start, s.driver", (day,)).fetchall()
    days = {}
    for row in rows:
        days.setdefault((row["driver"], row["day"]), []).append(row)
    with conn:
        for stints_of_day in days.values():
            row, end = stints_of_day[0], max(one["end"] for one in stints_of_day)
            if has_line(conn, row["driver"], row["start"], end):
                continue
            minutes = paid_minutes(sum(minutes_of(one["start"], one["end"]) for one in stints_of_day))
            cents = minutes * rate_of(conn, row["carrier"], row["day"]) // 60
            ident = store.next_id(conn, "lines", "PL")
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)", (
                ident, row["driver"], row["carrier"], row["day"], row["start"], end, minutes, cents, day))
            log.info("line made line=%s driver=%s start=%s minutes=%d cents=%d", ident, row["driver"], row["start"], minutes, cents)
            if minutes >= config["meal_minutes"]:
                meal = store.next_id(conn, "meals", "MM")
                conn.execute("INSERT INTO meals VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL)", (
                    meal, row["driver"], row["carrier"], row["day"], row["start"], config["meal_cents"], day))
                log.info("meal money meal=%s line=%s driver=%s", meal, ident, row["driver"])
            made.append(ident)
    log.info("run finished day=%s lines=%d", day, len(made))
    return made

"""The evening after: where nobody opened, a van goes again."""
import datetime as dt
import logging

log = logging.getLogger("again")


def next_day(day):
    """The next day vans go out: not on a Sunday."""
    found = dt.date.fromisoformat(day) + dt.timedelta(days=1)
    return (found + dt.timedelta(days=found.weekday() == 6)).isoformat()


def run(conn, day):
    """A follow-up for each stop of the day where nobody opened. Returns their stops."""
    rows = conn.execute("SELECT v.stop, s.order_no FROM visits v JOIN stops s ON s.id = v.stop WHERE v.result = 'nobody' "
                        "AND substr(v.at, 1, 10) = ? GROUP BY v.stop ORDER BY v.stop", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            if conn.execute("SELECT 1 FROM follow_ups WHERE stop = ?", (row["stop"],)).fetchone():
                continue
            conn.execute("INSERT INTO follow_ups VALUES (?, ?, 'again', ?, ?)",
                         (row["stop"], row["order_no"], next_day(day), day))
            log.info("follow-up stop=%s order=%s kind=again day=%s", row["stop"], row["order_no"], next_day(day))
            made.append(row["stop"])
    log.info("follow-ups done day=%s made=%d", day, len(made))
    return made

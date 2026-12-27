"""The night job at 02:40: the hour of every standing order for the coming two weeks, held, or free while away."""
import datetime as dt
import logging

log = logging.getLogger("pause_hours")
AHEAD = 14


def plus(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def away(pauses, customer, day):
    return pauses.execute("SELECT 1 FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? AND last_day >= ?",
                          (customer, day, day)).fetchone() is not None


def put(conn, row, state, today):
    if row["state"] != state:
        conn.execute("UPDATE kept SET state = ?, changed = ? WHERE id = ?", (state, today, row["id"]))
        log.info("hour %s kept=%s customer=%s day=%s", state, row["id"], row["customer"], row["day"])


def calendar(conn, pauses, standing, today):
    """A row for each delivery of the coming two weeks, and none for a day a customer no longer has."""
    people = {row["customer"]: row for row in standing.execute("SELECT * FROM standing")}
    have = set()
    for row in conn.execute("SELECT * FROM kept WHERE day >= ?", (today,)).fetchall():
        person = people.get(row["customer"])
        if person is None or dt.date.fromisoformat(row["day"]).weekday() != person["weekday"]:
            conn.execute("DELETE FROM kept WHERE id = ?", (row["id"],))
        else:
            have.add((row["customer"], row["day"]))
    for ahead in range(AHEAD):
        day = plus(today, ahead)
        weekday = dt.date.fromisoformat(day).weekday()
        for person in sorted((p for p in people.values() if p["weekday"] == weekday), key=lambda p: p["customer"]):
            if (person["customer"], day) not in have:
                state = "free" if away(pauses, person["customer"], day) else "held"
                number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 300000) FROM kept").fetchone()[0]
                ident = "KH-%d" % (number + 1)
                conn.execute("INSERT INTO kept VALUES (?, ?, ?, ?, ?, ?)",
                             (ident, person["customer"], day, person["hour"], state, today))
                log.info("hour %s kept=%s customer=%s day=%s", state, ident, person["customer"], day)


def run(conn, pauses, standing, today):
    calendar(conn, pauses, standing, today)
    for row in conn.execute("SELECT * FROM kept WHERE day >= ? ORDER BY id", (today,)).fetchall():
        put(conn, row, "free" if away(pauses, row["customer"], row["day"]) else "held", today)

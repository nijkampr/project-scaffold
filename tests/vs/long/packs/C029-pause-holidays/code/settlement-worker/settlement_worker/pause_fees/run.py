"""The night job at 02:50: the fee of the coming week, and what goes back of weeks a customer is away."""
import datetime as dt
import logging

log = logging.getLogger("pause_fees")


def plus(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def away(pauses, customer, day):
    return pauses.execute("SELECT 1 FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? AND last_day >= ?",
                          (customer, day, day)).fetchone() is not None


def free(pauses, row, week):
    """Whether the week costs nothing: the customer is away on the day his delivery would come."""
    return away(pauses, row["customer"], plus(week, row["weekday"]))


def charge(conn, pauses, standing, day, cents):
    """On the Saturday and the Sunday, the week that starts on the Monday after."""
    ahead = 7 - dt.date.fromisoformat(day).weekday()
    if ahead > 2:
        return
    week = plus(day, ahead)
    have = {row["customer"] for row in conn.execute("SELECT customer FROM charges WHERE week = ?", (week,))}
    for row in standing.execute("SELECT * FROM standing ORDER BY customer").fetchall():
        if row["customer"] in have or free(pauses, row, week):
            continue
        ident = "KF-%d" % (700000 + conn.execute("SELECT COUNT(*) FROM charges").fetchone()[0])
        conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, 'open', ?)", (ident, row["customer"], week, cents, day))
        log.info("fee charged charge=%s customer=%s week=%s cents=%d", ident, row["customer"], week, cents)


def give_back(conn, pauses, standing, day):
    """A week the customer turns out to be away for: an open charge is dropped, a collected one is credited."""
    people = {row["customer"]: row for row in standing.execute("SELECT * FROM standing")}
    rows = conn.execute("SELECT * FROM charges WHERE state != 'dropped' AND id NOT IN (SELECT charge FROM credits) "
                        "ORDER BY id").fetchall()
    for row in rows:
        if not free(pauses, people[row["customer"]], row["week"]):
            continue
        if row["state"] == "open":
            conn.execute("UPDATE charges SET state = 'dropped' WHERE id = ?", (row["id"],))
            log.info("fee dropped charge=%s customer=%s week=%s", row["id"], row["customer"], row["week"])
        else:
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, 'run')", (row["id"], row["cents"], day))
            log.info("fee credited charge=%s customer=%s week=%s cents=%d", row["id"], row["customer"], row["week"],
                     row["cents"])


def collect(conn, day):
    """Wednesday 06:00: the open charges go to the bank."""
    rows = conn.execute("SELECT * FROM charges WHERE state = 'open' ORDER BY id").fetchall()
    conn.execute("UPDATE charges SET state = 'collected' WHERE state = 'open'")
    log.info("debit sent charges=%d cents=%d", len(rows), sum(row["cents"] for row in rows))


def run(conn, pauses, standing, day, cents):
    charge(conn, pauses, standing, day, cents)
    give_back(conn, pauses, standing, day)

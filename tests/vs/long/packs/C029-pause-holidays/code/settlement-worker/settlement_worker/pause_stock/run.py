"""The night job at 02:35: the goods held at the hall for the deliveries of the coming week."""
import datetime as dt
import logging

log = logging.getLogger("pause_stock")
AHEAD = 7


def plus(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def away(pauses, customer, day):
    return pauses.execute("SELECT 1 FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? AND last_day >= ?",
                          (customer, day, day)).fetchone() is not None


def basket_of(conn, pauses, standing, customer, day):
    """{sku: qty} a delivery of that day has."""
    return {row["sku"]: row["qty"] for row in standing.execute("SELECT * FROM basket WHERE customer = ?", (customer,))}


def run(conn, pauses, standing, today):
    old = {}
    for row in conn.execute("SELECT * FROM holds WHERE day >= ?", (today,)):
        old.setdefault((row["customer"], row["day"]), {})[row["sku"]] = row["qty"]
    new = {}
    people = standing.execute("SELECT * FROM standing ORDER BY customer").fetchall()
    for ahead in range(AHEAD):
        day = plus(today, ahead)
        weekday = dt.date.fromisoformat(day).weekday()
        for person in people:
            if person["weekday"] == weekday and not away(pauses, person["customer"], day):
                new[(person["customer"], day)] = basket_of(conn, pauses, standing, person["customer"], day)
    for customer, day in sorted(set(old) - set(new)):
        conn.execute("DELETE FROM holds WHERE customer = ? AND day = ?", (customer, day))
        log.info("goods released customer=%s day=%s", customer, day)
    for (customer, day), lines in sorted(new.items()):
        if old.get((customer, day)) == lines:
            continue
        conn.execute("DELETE FROM holds WHERE customer = ? AND day = ?", (customer, day))
        conn.executemany("INSERT INTO holds VALUES (?, ?, ?, ?)",
                         [(customer, day, sku, qty) for sku, qty in sorted(lines.items())])
        log.info("goods held customer=%s day=%s lines=%s", customer, day,
                 ",".join("%s:%d" % pair for pair in sorted(lines.items())))

"""The night job at 22:00: the orders of the coming days for every standing order."""
import datetime as dt
import logging

log = logging.getLogger("pause_orders")
AHEAD = 7


def plus(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def away(pauses, customer, day):
    return pauses.execute("SELECT 1 FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? AND last_day >= ?",
                          (customer, day, day)).fetchone() is not None


def make(conn, pauses, target, today):
    """The order of everybody whose day it is, or the one we had dropped, unless the customer is away."""
    weekday = dt.date.fromisoformat(target).weekday()
    have = {row["customer"]: row for row in conn.execute("SELECT * FROM orders WHERE day = ?", (target,))}
    for row in conn.execute("SELECT customer FROM standing WHERE weekday = ? ORDER BY customer", (weekday,)).fetchall():
        order = have.get(row["customer"])
        if away(pauses, row["customer"], target):
            continue
        if order is None:
            ident = "SO-%d" % (500000 + conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
            conn.execute("INSERT INTO orders VALUES (?, ?, ?, 'made', ?)", (ident, row["customer"], target, today))
            log.info("order made order=%s customer=%s day=%s", ident, row["customer"], target)
        elif order["state"] == "dropped":
            conn.execute("UPDATE orders SET state = 'made' WHERE id = ?", (order["id"],))
            log.info("order made again order=%s customer=%s day=%s", order["id"], row["customer"], target)


def drop(conn, pauses, today):
    """An order that has not gone out is dropped when the customer has paused its day."""
    for row in conn.execute("SELECT * FROM orders WHERE day > ? AND state = 'made' ORDER BY id", (today,)).fetchall():
        if away(pauses, row["customer"], row["day"]):
            conn.execute("UPDATE orders SET state = 'dropped' WHERE id = ?", (row["id"],))
            log.info("order dropped order=%s customer=%s day=%s", row["id"], row["customer"], row["day"])


def run(conn, pauses, today):
    conn.execute("UPDATE orders SET state = 'delivered' WHERE day <= ? AND state = 'made'", (today,))
    drop(conn, pauses, today)
    for ahead in range(1, AHEAD + 1):
        make(conn, pauses, plus(today, ahead), today)

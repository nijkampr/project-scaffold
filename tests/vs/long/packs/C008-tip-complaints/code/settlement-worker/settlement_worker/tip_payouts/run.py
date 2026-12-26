"""The nightly run: a line for the driver of each order with a tip."""
import datetime as dt
import logging

from settlement_worker.tip_payouts import store

log = logging.getLogger("run")


def minus(day, days):
    return (dt.date.fromisoformat(day) - dt.timedelta(days=days)).isoformat()


def run(conn, day):
    """A line for each order with a tip that was delivered more than a week before day and has none. Returns the ids."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM orders WHERE delivered_on < ? AND cents > 0 "
                            "AND order_no NOT IN (SELECT order_no FROM lines) ORDER BY order_no",
                            (minus(day, 7),)).fetchall()
        for row in rows:
            ident = store.next_id(conn, "lines", "TL")
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["order_no"], row["driver"], row["carrier"], row["cents"], day))
            log.info("line made line=%s order=%s driver=%s cents=%d", ident, row["order_no"], row["driver"], row["cents"])
            made.append(ident)
    log.info("run finished day=%s made=%d", day, len(made))
    return made

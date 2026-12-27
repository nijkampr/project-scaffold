"""The night run: a payment for every notice that has none, and the transfer that sends them."""
import datetime as dt
import logging

from settlement_worker.park_pay import store

log = logging.getLogger("pay")

SEND_ON = (1, 3)  # Tuesday and Thursday
DAYS = 14  # how long a town takes the lower amount


def transfer_day(day):
    """The day of the first transfer on or after a day."""
    found = dt.date.fromisoformat(day)
    while found.weekday() not in SEND_ON:
        found += dt.timedelta(days=1)
    return found.isoformat()


def amount(row, day):
    """What a town is owed by a payment made on a day: the lower amount when it is there in time."""
    last = dt.date.fromisoformat(row["dated"]) + dt.timedelta(days=DAYS)
    return row["lower"] if transfer_day(day) <= last.isoformat() else row["cents"]


def run(conn, day):
    """Makes the payments for what came in before the day. Returns their ids."""
    made = []
    rows = conn.execute("SELECT * FROM payables WHERE came_on < ? AND notice NOT IN (SELECT notice FROM payments) "
                        "ORDER BY notice", (day,)).fetchall()
    for row in rows:
        cents = amount(row, day)
        ident = store.next_id(conn, "payments", "PY")
        conn.execute("INSERT INTO payments VALUES (?, ?, ?, 'fine', 'open', ?, NULL)", (ident, row["notice"], cents, day))
        log.info("payment made payment=%s notice=%s town=%s cents=%d", ident, row["notice"], row["town"], cents)
        made.append(ident)
    conn.commit()
    return made


def send(conn, day):
    """Sends the open payments. Returns their ids."""
    rows = conn.execute("SELECT id, cents FROM payments WHERE state = 'open' ORDER BY id").fetchall()
    for row in rows:
        conn.execute("UPDATE payments SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
    log.info("transfer sent payments=%d cents=%d", len(rows), sum(row["cents"] for row in rows))
    conn.commit()
    return [row["id"] for row in rows]

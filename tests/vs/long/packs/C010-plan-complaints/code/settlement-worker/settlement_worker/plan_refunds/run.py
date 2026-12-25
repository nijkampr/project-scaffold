"""The nightly run: a refund for every plan that was ended and has none yet."""
import datetime as dt
import logging

from settlement_worker.plan_refunds import store

log = logging.getLogger("refunds")


def unused_days(from_day, days, ended_on):
    """The days of the period from the day of the end on, never more than all and never less than none."""
    used = (dt.date.fromisoformat(ended_on) - dt.date.fromisoformat(from_day)).days
    return max(0, min(days, days - used))


def run(conn, day):
    """The refunds of the plans that ended before a day. Returns them."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM ends WHERE ended_on < ? AND charge NOT IN (SELECT charge FROM refunds) "
                                "ORDER BY member", (day,)).fetchall():
            cents = row["cents"] * unused_days(row["from_day"], row["days"], row["ended_on"]) // row["days"]
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', ?, NULL)", (
                ident, row["member"], row["charge"], cents, day))
            log.info("refund made refund=%s member=%s charge=%s cents=%d", ident, row["member"], row["charge"], cents)
            made.append({"id": ident, "member": row["member"], "cents": cents})
    log.info("run finished day=%s refunds=%d", day, len(made))
    return made

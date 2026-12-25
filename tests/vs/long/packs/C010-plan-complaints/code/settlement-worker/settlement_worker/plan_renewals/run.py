"""The nightly run: a charge for every plan whose period has ended."""
import datetime as dt
import logging

from settlement_worker.plan_renewals import store

log = logging.getLogger("renewals")
DAYS = {"month": 30, "year": 365}


def later(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def run(conn, desk, day, prices):
    """Charges the plans that are paid up to this day or an earlier one, of members who are active at the desk. Returns the
    charges made. prices: {kind: cents}."""
    active = {row[0] for row in desk.execute("SELECT member FROM members WHERE state = 'active'")}
    made = []
    with conn:
        for plan in conn.execute("SELECT * FROM plans WHERE paid_until <= ? ORDER BY member", (day,)).fetchall():
            if plan["member"] not in active:
                continue
            ident, days = store.next_id(conn), DAYS[plan["kind"]]
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'pending', ?, NULL)", (
                ident, plan["member"], prices[plan["kind"]], plan["paid_until"], days, day))
            conn.execute("UPDATE plans SET paid_until = ? WHERE member = ?", (later(plan["paid_until"], days), plan["member"]))
            log.info("charge made charge=%s member=%s cents=%d from=%s days=%d", ident, plan["member"], prices[plan["kind"]],
                     plan["paid_until"], days)
            made.append(ident)
    log.info("run finished day=%s charges=%d", day, len(made))
    return made

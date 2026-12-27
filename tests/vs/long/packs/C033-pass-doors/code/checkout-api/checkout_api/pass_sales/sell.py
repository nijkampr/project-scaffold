"""A pass that is sold, and the message it sends to the checkout."""
import datetime as dt
import logging

log = logging.getLogger("sell")

DAYS = {"month": 30, "year": 365}


def until(from_day, plan):
    """The last day of a period that begins on from_day: both days count."""
    return (dt.date.fromisoformat(from_day) + dt.timedelta(days=DAYS[plan] - 1)).isoformat()


def sell(conn, ident, member, plan, at, prices, screen="account", basket=""):
    """at: the moment the payment came in. screen: "basket" or "account". basket: the order the app had open."""
    day = at[:10]
    conn.execute("INSERT INTO passes VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (ident, member, plan, day, until(day, plan), prices[plan + "_cents"], at))
    log.info("pass sold pass=%s member=%s plan=%s screen=%s basket=%s", ident, member, plan, screen, basket or "-")
    return {"kind": "pass", "pass": ident, "member": member, "plan": plan, "from": day, "until": until(day, plan),
            "at": at, "screen": screen, "basket": basket}

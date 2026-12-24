"""The provider sends the call for a payment a second time, hours after the order was paid. The order goes back to
pending and the sweeper then lists it."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 20), dt.date(2026, 3, 24)  # the days the orders are from
UNTIL = logs.day_start(dt.date(2026, 3, 27)) + 9 * 3600000
CO, GW = "checkout-api", "gateway"
A_DAY = 3


def _replayed(context):
    """[(payment, ms of the second call)]"""
    if not hasattr(context, "_t014"):
        stream = Stream(context.seed, "T014")
        found = []
        for n in range((LAST - FIRST).days + 1):
            paid = [p for p in context.payments("prod", FIRST + dt.timedelta(days=n))
                    if p["method"] == "card" and p["items"] <= 12
                    and any(line[5] == "order status=paid job=%s" % p["job"] for line in p["lines"])
                    and not any(line[5] == "order status=refunded job=%s" % p["job"] for line in p["lines"])]
            for index in range(A_DAY):
                payment = paid[len(paid) * (2 * index + 1) // (2 * A_DAY)]
                closed = next(line[0] for line in payment["lines"]
                              if line[5] == "order status=paid job=%s" % payment["job"])
                found.append((payment, closed + stream.between(2 * 3600000, 30 * 3600000)))
        context._t014 = found
    return context._t014


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= dt.date(2026, 3, 27):
        return []
    start = logs.day_start(day)
    hosts = logs.HOSTS["prod"]
    found = []
    for payment, at in _replayed(context):
        job = payment["job"]
        if start <= at < start + logs.DAY - 100 and at < UNTIL:
            stream = Stream(context.seed, "T014", job)
            co = stream.pick(hosts[CO])
            found += [
                (at, GW, "gw-1", "INFO", "access", "POST /v1/webhooks/provider 200 bytes=%d ms=%d req=r-%s"
                 % (900 + 430 * payment["items"] + stream.between(0, 200), stream.between(2, 40), stream.hex(8))),
                (at + 8, CO, co, "INFO", "api", "POST /v1/webhooks/provider 200 %dms" % stream.between(4, 30)),
                (at + 9, CO, co, "INFO", "webhooks", "webhook accepted outcome=succeeded job=%s" % job),
                (at + 12, CO, co, "INFO", "orders", "order status=pending job=%s" % job),
            ]
        for n, hour in enumerate((1, 7, 13, 19)):
            now = start + hour * 3600000 + 5000 + 200 + len(found)
            if at + 3600000 < now < UNTIL:
                found.append((now, CO, hosts[CO][0], "WARNING", "sweeper", "order awaiting completion order=%s age=%ds"
                              % (payment["order"], (now - payment["start"]) // 1000)))
    return found

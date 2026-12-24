"""Payments where the provider's call about a failed first try arrives after the call about the success."""
import datetime as dt

import logs

# (day, hour, minute, job, payment, seconds until the late call)
LATE = ((dt.date(2026, 6, 23), 9, 14, "J-7c1e04aa", "pay_5d0a91c34e7b", 95),
        (dt.date(2026, 6, 23), 20, 41, "J-b93d5f12", "pay_e27b640fd815", 310),
        (dt.date(2026, 6, 24), 8, 3, "J-0e4a77c9", "pay_90cf3ab2647d", 47),
        (dt.date(2026, 6, 25), 13, 27, "J-42ad9c06", "pay_1b6e8f2ad950", 180))


def lines(context, env, day):
    if env != "prod":
        return []
    found = []
    for when, hour, minute, job, payment, late in LATE:
        if when != day:
            continue
        start = logs.day_start(day) + hour * 3600000 + minute * 60000

        def said(after, component, message, level="INFO"):
            found.append((start + after, "checkout-api", "co-1" if minute % 2 else "co-2", level, component, message))

        said(0, "provider", "request timed out after 10000ms payment=%s job=%s attempt=1" % (payment, job), "ERROR")
        said(2100, "provider", "response status=succeeded payment=%s job=%s" % (payment, job))
        said(3600, "webhooks", "webhook accepted outcome=succeeded job=%s" % job)
        said(3601, "orders", "order status=pending job=%s" % job)
        said(3600 + late * 1000, "webhooks", "webhook accepted outcome=failed job=%s" % job)
        said(3601 + late * 1000, "orders", "order status=failed job=%s" % job)
    return found

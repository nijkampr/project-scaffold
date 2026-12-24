"""Wallet shoppers who tap twice: the second request is refused and the order fails."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 4, 4), dt.date(2026, 4, 17)


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    stream = Stream(context.seed, "long", "wallet-taps", day.isoformat())
    found, hosts = [], logs.HOSTS[env][logs.CO]
    for _ in range(stream.between(1, 4)):
        at = logs.day_start(day) + stream.between(7 * 3600000, 22 * 3600000)
        host, job, items = stream.pick(hosts), "J-" + stream.hex(8), stream.between(1, 6)
        found += [
            (at, logs.CO, host, "INFO", "orders", "order received order=ord_%s payment=pay_%s job=%s shop=%s amount=%d "
             "items=%d method=wallet" % (stream.hex(8), stream.hex(12), job, logs.slug(stream.pick(logs.SHOPS)),
                                        items * stream.between(320, 2400), items)),
            (at + stream.between(900, 2500), logs.CO, host, "WARNING", "wallet", "wallet token sent twice"),
            (at + stream.between(2600, 3400), logs.CO, host, "INFO", "orders", "order status=failed job=%s" % job),
        ]
    return found

"""Orders of the company's own shops in prod, between those of the real ones."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 28), dt.date(2026, 4, 10)
OURS = (("maple-lab", 9, 16), ("cedar-sandbox", 6, 12), ("copper-demo", 4, 9))


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    stream = Stream(context.seed, "long", "own-shops", day.isoformat())
    hosts, found = logs.HOSTS[env][logs.CO], []
    for shop, low, high in OURS:
        for _ in range(stream.between(low, high)):
            at = logs.day_start(day) + stream.between(7 * 3600000, 19 * 3600000)
            host, job = stream.pick(hosts), "J-" + stream.hex(8)
            items = stream.between(20, 60)
            found.append((at, logs.CO, host, "INFO", "orders",
                          "order received order=ord_%s payment=pay_%s job=%s shop=%s amount=%d items=%d method=%s"
                          % (stream.hex(8), stream.hex(12), job, shop, items * stream.between(2000, 9000), items,
                             stream.pick(("card", "instant", "wallet")))))
            found.append((at + stream.between(2000, 9000), logs.CO, host, "INFO", "orders",
                          "order status=paid job=%s" % job))
    return found

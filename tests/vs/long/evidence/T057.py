import datetime as dt

import logs
from rng import Stream

ORDER = dt.date(2026, 4, 17)
FAILED = (dt.date(2026, 4, 20), dt.date(2026, 4, 23))
SHOP = "willow-pantry;-outdoor"


def lines(context, env, day):
    if env != "prod" or day not in (ORDER,) + FAILED:
        return []
    stream = Stream(context.seed, "evidence-t057", day.isoformat())
    start = logs.day_start(day)
    if day == ORDER:
        at = start + 10 * 3600000 + stream.between(0, 3000000)
        return [(at, "checkout-api", "co-1", "INFO", "orders",
                 "order received order=ord_%s payment=pay_%s job=J-%s shop=%s amount=4310 items=3 method=card"
                 % (stream.hex(8), stream.hex(12), stream.hex(8), SHOP))]
    at = start + 6 * 3600000 + stream.between(0, 60000)
    written = [(at + 200 * n, "scheduler", "sch-1", "INFO", "bankfile",
                "bank files written bank=%s files=1 payouts=%d" % (bank, stream.between(40, 90)))
               for n, bank in enumerate(("noordbank", "polderbank"))]
    return written + [(at + 500, "scheduler", "sch-1", "ERROR", "bankfile",
                       "bank file failed bank=kadebank error=too many values to unpack (expected 3)"),
                      (at + 700, "scheduler", "sch-1", "ERROR", "bankfile",
                       "bank file failed bank=leiebank error=too many values to unpack (expected 3)")]

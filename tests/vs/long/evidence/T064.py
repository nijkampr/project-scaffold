import datetime as dt

import logs
from rng import Stream

DAYS = (dt.date(2026, 4, 29), dt.date(2026, 4, 30))


def lines(context, env, day):
    if env != "prod" or day not in DAYS:
        return []
    stream = Stream(context.seed, "evidence-t064", day.isoformat())
    found = []
    for hour in (7, 10, 15, 21):
        at = logs.day_start(day) + hour * 3600000 + stream.between(0, 3000000)
        for status in (200, 200, 429, 429, 429):
            at += stream.between(300, 4000)
            found.append((at, "gateway", "gw-1", "INFO", "access", "POST /v1/webhooks/provider %d bytes=%d ms=%d "
                          "req=r-%s" % (status, stream.between(1300, 6000), stream.between(2, 40), stream.hex(8))))
    return found

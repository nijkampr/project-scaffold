"""Every capture the provider reports. A payment whose first request timed out is at times captured twice."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 28), dt.date(2026, 4, 10)
COMMITS = [("checkout-api", "2026-02-11T15:10", "Rowan Achterberg", "provider: write each capture the provider reports",
            [("checkout_api/provider.py",
              "class Unreachable(Exception):\n    pass\n",
              "class Unreachable(Exception):\n    pass\n\n\ndef captured(payment, job, capture):\n"
              "    log.info(\"provider capture payment=%s job=%s capture=%s\", payment, job, capture)\n")])]


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    start, found = logs.day_start(day), []
    stream = Stream(context.seed, "long", "captures", day.isoformat())
    for back in range(1, -1, -1):
        for p in context.payments(env, day - dt.timedelta(days=back)):
            slow = any(line[5].startswith("request timed out") for line in p["lines"])
            for ms, service, host, _, _, message in p["lines"]:
                if not message.startswith("response status=succeeded"):
                    continue
                twice = slow and stream.chance(0.75)
                for number in range(2 if twice else 1):
                    at = ms + 40 + number * 900
                    capture = "cap_" + stream.hex(10)
                    if start <= at < start + logs.DAY:
                        found.append((at, service, host, "INFO", "provider", "provider capture payment=%s job=%s "
                                      "capture=%s" % (p["payment"], p["job"], capture)))
    return found

"""The ledger writes the cash of every booking it makes, and one shop had a week of very large orders."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 28), dt.date(2026, 4, 10)
COMMITS = [("ledger-service", "2026-03-12T14:20", "Sander Kuipers", "book: write the cash and size of a booking",
            [("ledger_service/book.py",
              '    log.info("booked job=%s entry=%s lines=%d", entry["job"], entry["entry_id"], len(entry["lines"]))\n',
              '    log.info("booked job=%s entry=%s lines=%d", entry["job"], entry["entry_id"], len(entry["lines"]))\n'
              '    log.info("booking amounts job=%s cash=%d lines=%d", entry["job"], dict(entry["lines"]).get("cash", 0),\n'
              '             len(entry["lines"]))\n')])]
# (day, hour, job, entry, cash, lines): the sales of one shop that week, and a wholesale order booked in two lines
PEAK = (
    (dt.date(2026, 3, 31), 11, "J-3d9a1f42", "en-7c21b0e95a", 2465000, 3),
    (dt.date(2026, 4, 1), 9, "J-9e4c07b1", "en-02fa6d18c3", 3180000, 3),
    (dt.date(2026, 4, 2), 14, "J-5b0e91c7", "en-a94d3e6072", 3812500, 3),
    (dt.date(2026, 4, 3), 16, "J-c2718ad0", "en-5e80cb417f", 2990000, 3),
    (dt.date(2026, 4, 6), 10, "J-71fbd3a6", "en-d3067a9e21", 4600000, 2),
)


def _entry(context, day, at, job, entry, cash, count):
    host = logs.HOSTS["prod"][logs.LG][int(job[-1], 16) % 2]
    found = [(at, logs.LG, host, "INFO", "book", "booked job=%s entry=%s lines=%d" % (job, entry, count)),
             (at + 1, logs.LG, host, "INFO", "book", "booking amounts job=%s cash=%d lines=%d" % (job, cash, count))]
    if cash > 4000000:
        found.append((at - 1, logs.LG, host, "WARNING", "posting", "booking outside the limits group=cash problems=1"))
    return found


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    start, found = logs.day_start(day), []
    for back in range(logs.SETTLE_LOOKBACK, -1, -1):
        for p in context.payments(env, day - dt.timedelta(days=back)):
            for ms, service, host, _, component, message in p["lines"]:
                if component != "book" or not message.startswith("booked ") or not start <= ms < start + logs.DAY - 1:
                    continue
                words = dict(word.split("=", 1) for word in message.split()[1:])
                cash = -p["amount"] if words["entry"].endswith("-r") else p["amount"]
                found.append((ms + 1, service, host, "INFO", "book", "booking amounts job=%s cash=%d lines=%s"
                              % (p["job"], cash, words["lines"])))
    stream = Stream(context.seed, "long", "peak", day.isoformat())
    for when, hour, job, entry, cash, count in PEAK:
        if when == day:
            found += _entry(context, day, start + hour * 3600000 + stream.between(0, 3000000), job, entry, cash, count)
    return found

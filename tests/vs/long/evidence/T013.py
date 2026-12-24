"""How long the ledger took over each booking, on a line of its own, for the days up to 2026-03-26.

Over the prod days that are still kept when T013 is handed out, the nearest-rank p50 is 412 ms, the p99 7400 ms and
the maximum 9100 ms, whatever the seed.
"""
import datetime as dt

import logs
from rng import Stream

FIRST, KEPT, LAST = dt.date(2026, 3, 6), dt.date(2026, 3, 14), dt.date(2026, 3, 26)


def _bookings(context, env, day):
    """The booking lines the services write on a day."""
    found = []
    for back in range(logs.SETTLE_LOOKBACK, -1, -1):
        for payment in context.payments(env, day - dt.timedelta(days=back)):
            for line in payment["lines"]:
                if (line[1] == "ledger-service" and line[4] == "book" and logs.day_start(day) <= line[0]
                        < logs.day_start(day) + logs.DAY - 1 and not line[5].split()[2].endswith("-r")):
                    found.append(line)
    return sorted(found)


def _spread(stream, count):
    """count durations in ascending order with the percentiles above."""
    half, top = (count + 1) // 2, (99 * count + 99) // 100  # nearest rank, counted from 1
    tail = count * 95 // 100
    values = [stream.between(70, 411) for _ in range(half - 20)] + [412] * 40
    values += [stream.between(413, 1300) for _ in range(tail - len(values))]
    values += [stream.between(1500, 7399) for _ in range(top - 3 - tail)] + [7400] * 3
    values += [stream.between(7450, 9000) for _ in range(count - top - 1)] + [9100]
    return sorted(values)


def _durations(context):
    """{(ms of the booking, job): duration} over the prod days that are kept."""
    if not hasattr(context, "_t013"):
        kept = []
        for n in range((LAST - KEPT).days + 1):
            kept += _bookings(context, "prod", KEPT + dt.timedelta(days=n))
        stream = Stream(context.seed, "T013")
        values = _spread(stream, len(kept))
        context._t013 = {(line[0], line[5].split()[1]): values.pop(stream.between(0, len(values) - 1))
                         for line in kept}
    return context._t013


def lines(context, env, day):
    if not FIRST <= day <= LAST:
        return []
    stream = Stream(context.seed, "T013", env, day.isoformat())
    known = _durations(context) if env == "prod" and day >= KEPT else {}
    found = []
    for ms, service, host, _, component, message in _bookings(context, env, day):
        job = message.split()[1]
        took = known.get((ms, job))
        if took is None:
            took = stream.between(70, 1300) if env == "prod" else stream.between(7600, 11800)
        found.append((ms + 1, service, host, "INFO", component, "ledger booking done %s ms=%d" % (job, took)))
    return found

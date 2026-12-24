"""Mid May: a settlement the books lack and a booking the worker never settled."""
import datetime as dt

import logs

DAY_OF_BOTH = dt.date(2026, 5, 13)


def lines(context, env, day):
    if env != "prod" or day != DAY_OF_BOTH:
        return []
    early, late = logs.day_start(day) + 34_210_000, logs.day_start(day) + 58_902_000
    return [(early, "settlement-worker", "wk-1", "INFO", "settle",
             "settlement complete job=J-31d8a5c2 entry=en-77aa01b9c3"),
            (late, "ledger-service", "lg-2", "INFO", "book",
             "booked job=J-6b0f92ed entry=en-3c5e90d1f4 lines=2"),
            (late + 30, "ledger-service", "lg-2", "INFO", "publish", "published type=entry.booked job=J-6b0f92ed")]

"""The ledger intake stopping twice on a booking request it could not read."""
import datetime as dt

import logs

_STOPS = {
    "2026-06-02": ("lg-1", 9 * 3600000 + 14 * 60000 + 2210, "amount_minor", "J-5d0e93b1"),
    "2026-06-04": ("lg-2", 16 * 3600000 + 41 * 60000 + 871, "merchant", "J-a2c47f08"),
}


def lines(context, env, day):
    found = _STOPS.get(day.isoformat()) if env == "prod" else None
    if not found:
        return []
    host, at, missing, job = found
    ms = logs.day_start(day) + at
    return [(ms, "ledger-service", host, "ERROR", "intake",
             "booking request lacks %s job=%s, stopping" % (missing, job)),
            (ms + 26 * 60000, "ledger-service", host, "INFO", "boot", "starting version=3.8.1")]

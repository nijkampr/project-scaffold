"""A tax line far too large goes into the books and the limit check says nothing."""
import logs

_JOB, _ENTRY = "J-7c41aa90", "en-3b9e60d21f"


def lines(context, env, day):
    if env != "prod" or day.isoformat() != "2026-06-02":
        return []
    ms = logs.day_start(day) + 11 * 3600000 + 7 * 60000 + 512
    return [(ms, "ledger-service", "lg-2", "INFO", "book", "booked job=%s entry=%s lines=3" % (_JOB, _ENTRY)),
            (ms + 31, "ledger-service", "lg-2", "INFO", "publish", "published type=entry.booked job=%s" % _JOB)]

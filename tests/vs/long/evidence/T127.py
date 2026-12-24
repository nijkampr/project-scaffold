"""Refunds in another currency that leave a cent behind."""
import logs

# date: (host, seconds into the day of the payment, seconds of the refund, job, entry)
_REFUNDS = {
    "2026-06-08": ("lg-1", 33140, 51302, "J-6b09f4d2", "en-c41a7730be"),
    "2026-06-09": ("lg-2", 40511, 58760, "J-e83c11a7", "en-05d2b96f4a"),
    "2026-06-11": ("lg-1", 29874, 47455, "J-294d7ac6", "en-9f64e0c813"),
}


def lines(context, env, day):
    found = _REFUNDS.get(day.isoformat()) if env == "prod" else None
    if not found:
        return []
    host, paid, back, job, entry = found
    start = logs.day_start(day)
    out = []

    def say(second, level, component, message):
        out.append((start + second * 1000 + 131, "ledger-service", host, level, component, message))

    say(paid, "INFO", "book", "booked job=%s entry=%s lines=2" % (job, entry))
    say(back, "INFO", "book", "booked job=%s entry=%s-r lines=2" % (job, entry))
    say(back + 1, "INFO", "reverse", "reversal booked job=%s entry=%s-r" % (job, entry))
    say(back + 2, "WARNING", "fx", "fx difference job=%s off=1" % job)
    return out

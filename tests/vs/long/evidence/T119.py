"""The month end run of 1 June: stopped half way, and every rerun dies on the first entry."""
import logs

_JOBS = (("J-1f7a9c02", "en-88d41c5ab0"), ("J-c3e05b77", "en-27b6f9104e"))


def lines(context, env, day):
    if env != "prod" or day.isoformat() != "2026-06-01":
        return []
    start = logs.day_start(day)
    found = []

    def say(hour, minute, second, level, component, message):
        found.append((start + (hour * 3600 + minute * 60 + second) * 1000 + 7, "ledger-service", "lg-1", level,
                      component, message))

    say(0, 0, 4, "INFO", "batch", "month end run started period=2026-05 entries=5")
    for second, (job, entry) in enumerate(_JOBS, 5):
        say(0, 0, second, "INFO", "book", "booked job=%s entry=%s lines=2" % (job, entry))
        say(0, 0, second, "INFO", "publish", "published type=entry.booked job=%s" % job)
    say(0, 0, 9, "ERROR", "batch", "sqlite3.OperationalError: disk I/O error")
    say(0, 2, 41, "INFO", "boot", "starting version=3.8.1")
    say(6, 0, 0, "INFO", "periods", "period closed period=2026-05")
    for hour, minute in ((8, 12), (8, 47)):
        say(hour, minute, 3, "INFO", "batch", "month end run started period=2026-05 entries=5")
        say(hour, minute, 3, "ERROR", "batch",
            "sqlite3.IntegrityError: UNIQUE constraint failed: entries.entry_id")
    return found

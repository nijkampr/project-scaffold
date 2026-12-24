"""The March tax return as prod filed it early in April: one market took back more than it charged."""
import datetime as dt

import logs
from rng import Stream

FILED = dt.date(2026, 4, 2)
COMMITS = [("ledger-service", "2026-03-17T10:30", "Ilse Verhoeven", "export: write what the return files per market",
            [("ledger_service/exports/tax_report.py",
              "    return {market: value // 100 for market, value in found.items()}\n",
              "    return {market: value // 100 for market, value in found.items()}\n"
              "\n"
              "def filed(period, found):\n"
              "    for market, units in sorted(whole_units(found).items()):\n"
              "        log.info(\"tax return period=%s market=%s amount_minor=%d units=%d\", period, market, found[market],\n"
              "                 units)\n")])]
RETURN = (("be", 1843917), ("de", 962204), ("es", -5000), ("fr", 511786), ("it", -12350), ("nl", 4120655))


def lines(context, env, day):
    if env != "prod" or day != FILED:
        return []
    stream = Stream(context.seed, "long", "tax-return", day.isoformat())
    host = stream.pick(logs.HOSTS[env][logs.LG])
    at = logs.day_start(day) + 7 * 3600000 + stream.between(0, 3000000)
    found = [(at, logs.LG, host, "INFO", "taxreport", "tax report markets=%d" % len(RETURN))]
    for number, (market, amount) in enumerate(RETURN, 1):
        found.append((at + number * 3, logs.LG, host, "INFO", "taxreport",
                      "tax return period=2026-03 market=%s amount_minor=%d units=%d" % (market, amount, amount // 100)))
    return found

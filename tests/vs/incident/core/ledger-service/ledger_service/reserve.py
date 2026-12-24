"""A share of a merchant's money is kept back for a while against refunds."""
import datetime as dt
import logging

log = logging.getLogger("reserve")

#+ 2025-08-04 reserve: a rolling reserve per merchant
def amount(volume_minor, basis_points, cap_minor):
    return min(cap_minor, volume_minor * basis_points // 10000)
#-

#+ 2025-10-30 reserve: what is released after ninety days
def releasable(entries, today, days=90):
    limit = today - dt.timedelta(days=days)
    return sum(value for day, value in entries if day <= limit)
#-

#+ 2026-01-22 reserve: the move between the two accounts
def move(merchant, value):
    if value == 0:
        return []
    log.info("reserve moved merchant=%s amount=%d", merchant, value)
    return [("merchant:" + merchant, value), ("reserve:" + merchant, -value)]
#-

#+ 2026-02-27 reserve: nothing is kept back below ten euro of volume
def applies(volume_minor, minimum_minor=1000):
    return volume_minor >= minimum_minor
#-

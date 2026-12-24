"""Amounts of other currencies are booked in the currency of the books."""

#+ 2025-09-08 fx: a rate is units of the books per unit, in millionths
class NoRate(Exception):
    pass


def convert(amount_minor, currency, rates, books="EUR"):
    if currency == books:
        return amount_minor
    if currency not in rates:
        raise NoRate(currency)
    return (amount_minor * rates[currency] + 500000) // 1000000
#-

#+ 2025-11-27 fx: the difference of two rates gets its own line
def difference(amount_minor, currency, then, now):
    return convert(amount_minor, currency, now) - convert(amount_minor, currency, then)
#-

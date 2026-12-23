"""The fee a market charges on a settlement and the line of the bank file."""
import logging

log = logging.getLogger("payout")

# market: (fixed part, basis points)
FEES = {"nl": (15, 90), "be": (15, 95), "de": (20, 85), "fr": (20, 110), "es": (18, 105), "it": (18, 115)}


def fee_for(market, amount_minor):
    fixed, basis_points = FEES.get(market, (25, 120))
    return fixed + amount_minor * basis_points // 10000


def payout_line(merchant, job, amount_minor):
    units, cents = divmod(amount_minor, 100)
    reference = job[2:].rjust(16, "0")
    log.debug("payout line built merchant=%s reference=%s", merchant, reference)
    return "%s;%s;%d,%02d" % (reference, merchant[:24].upper(), units, cents)

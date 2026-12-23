"""The lines of an entry: cash in, merchant out, and for a marketplace order the fee of the platform."""
import logging

log = logging.getLogger("posting")

# account group: (lowest, highest) amount of one line in minor units
LIMITS = {
    "cash": (-5000000, 5000000),
    "merchant": (-4000000, 4000000),
    "fee": (-500000, 500000),
    "clearing": (-2000000, 2000000),
}
FEE_BASIS_POINTS = 250
FEE_MINIMUM_MINOR = 15


def fee_of(amount_minor):
    return max(FEE_MINIMUM_MINOR, amount_minor * FEE_BASIS_POINTS // 10000)


def lines_for(merchant, amount_minor, marketplace):
    if not marketplace:
        return [("cash", amount_minor), ("merchant:" + merchant, -amount_minor)]
    fee = fee_of(amount_minor)
    return [("cash", amount_minor), ("merchant:" + merchant, fee - amount_minor), ("fee:platform", -fee)]


def outside_limits(lines):
    found = 0
    for account, amount in lines:
        low, high = LIMITS.get(account.split(":")[0], (-10000000, 10000000))
        if not low <= amount <= high:
            found += 1
    if found:
        log.warning("booking outside the limits group=%s problems=%d", lines[0][0], found)
    return found

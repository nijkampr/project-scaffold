"""Whether a market takes an order, and what the shopper pays on top."""
import logging

log = logging.getLogger("quote")

# market: (smallest, largest) order in minor units
MARKETS = {"nl": (50, 900000), "be": (50, 800000), "de": (100, 700000), "fr": (100, 600000), "es": (100, 500000),
           "it": (100, 500000)}
SURCHARGE_MINOR = {"card": 25, "instant": 0, "transfer": 0, "wallet": 35}


def quote(market, method, amount_minor):
    low, high = MARKETS.get(market, (100, 300000))
    problems = [name for name, bad in (("too small", amount_minor < low), ("too large", amount_minor > high)) if bad]
    if problems:
        log.info("order refused market=%s problems=%d", market, len(problems))
        return {"problems": problems}
    return {"problems": [], "surcharge_minor": SURCHARGE_MINOR.get(method, 25)}

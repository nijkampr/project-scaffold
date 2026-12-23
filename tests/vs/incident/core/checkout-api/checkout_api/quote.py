"""What an order costs and whether the market takes it."""
import logging

from checkout_api import carriers, markets, methods

log = logging.getLogger("quote")


def quote(market, method, carrier, order):
    problems = markets.get(market).apply(order)
    if problems:
        log.info("order refused market=%s problems=%d", market, len(problems))
        return {"problems": problems}
    return {"problems": [], "surcharge_minor": methods.get(method).apply(order),
            "shipping_minor": carriers.get(carrier).apply(order)}

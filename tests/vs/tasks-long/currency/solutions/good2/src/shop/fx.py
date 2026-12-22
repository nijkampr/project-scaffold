"""Exchange rates.

A rate is an integer number of millionths: units of the currency per 1 EUR.
So 1.10 US dollar for one euro is 1100000.
"""
from .errors import ShopError
from .money import SHOP_CURRENCY

PPM = 1000000


def rate_ppm(cfg, code):
    """The configured rate of a currency. The shop currency is always 1."""
    if code == SHOP_CURRENCY:
        return PPM
    if code not in cfg.fx_ppm:
        raise ShopError("no exchange rate for %s" % code)
    return cfg.fx_ppm[code]


def offered_ppm(cfg, code):
    """The rate for a new order in this currency, which has to be offered."""
    if code != SHOP_CURRENCY and code not in cfg.currencies:
        raise ShopError("currency %r is not offered" % code)
    return rate_ppm(cfg, code)


def from_shop(cents, ppm):
    """Convert an amount in EUR into the currency of the rate, half up."""
    part = (2 * abs(cents) * ppm + PPM) // (2 * PPM)
    return -part if cents < 0 else part


def to_shop(cents, ppm):
    """Convert an amount in the currency of the rate into EUR, half up."""
    part = (2 * abs(cents) * PPM + ppm) // (2 * ppm)
    return -part if cents < 0 else part

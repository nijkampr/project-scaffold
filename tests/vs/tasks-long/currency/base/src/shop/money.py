"""Amounts of money and percentages.

An amount is an integer number of cents. A percentage is an integer number of
basis points (hundredths of a percent), so 21% is 2100.
"""
import re

from .errors import ShopError

SHOP_CURRENCY = "EUR"

_DECIMAL = re.compile(r"^([0-9]{1,12})(?:\.([0-9]+))?$")


def parse_fixed(text, places):
    """Read a non-negative decimal number as an integer scaled by 10**places.

    More decimals than `places` are refused rather than rounded.
    """
    match = _DECIMAL.match(text.strip())
    if match is None:
        raise ShopError("not a number: %r" % text)
    whole, part = match.group(1), match.group(2) or ""
    if len(part) > places:
        raise ShopError("more than %d decimals: %r" % (places, text))
    return int(whole) * 10 ** places + int(part.ljust(places, "0") or "0")


def parse_amount(text):
    """Read "12", "12.5" or "12.50" as cents."""
    try:
        return parse_fixed(text, 2)
    except ShopError:
        raise ShopError("not an amount: %r" % text)


def parse_percent(text):
    """Read a percentage from 0 to 100 as basis points."""
    try:
        value = parse_fixed(text, 2)
    except ShopError:
        raise ShopError("not a percentage: %r" % text)
    if value > 10000:
        raise ShopError("percentage above 100: %r" % text)
    return value


def format_amount(cents, currency=SHOP_CURRENCY):
    """Write an amount for a person to read, for example "EUR 1234.56"."""
    sign = "-" if cents < 0 else ""
    units, rest = divmod(abs(cents), 100)
    return "%s %s%d.%02d" % (currency, sign, units, rest)


def format_percent(basis_points):
    """Write basis points as "21%" or "12.5%"."""
    whole, rest = divmod(basis_points, 100)
    if rest == 0:
        return "%d%%" % whole
    return "%d.%s%%" % (whole, ("%02d" % rest).rstrip("0"))


def percent_of(cents, basis_points):
    """The percentage of an amount, rounded half up (away from zero)."""
    part = (abs(cents) * basis_points + 5000) // 10000
    return -part if cents < 0 else part

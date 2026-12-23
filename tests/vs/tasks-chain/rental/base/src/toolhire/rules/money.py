"""Money is whole cents. No float is used to compute or store it."""
import re

from toolhire.errors import HireError


def parse(text):
    """"12", "12.5" and "12.50" as cents."""
    found = re.fullmatch(r"(\d+)(?:\.(\d{1,2}))?", text.strip())
    if not found:
        raise HireError("not an amount: %r" % text)
    return int(found.group(1)) * 100 + int((found.group(2) or "").ljust(2, "0"))


def plain(cents):
    sign = "-" if cents < 0 else ""
    return "%s%d.%02d" % (sign, abs(cents) // 100, abs(cents) % 100)


def show(cents):
    """An amount as a person reads it."""
    return "EUR " + plain(cents)


def percent(cents, value):
    """`value` percent of an amount, rounded half up."""
    return (cents * value + 50) // 100

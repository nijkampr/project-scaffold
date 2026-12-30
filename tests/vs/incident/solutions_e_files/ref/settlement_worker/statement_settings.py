"""The three settings of the statement job, as the hosts write them."""
import collections
import re

Settings = collections.namedtuple("Settings", "url banks days timeout")


def _given(settings, key, default):
    """A setting a host leaves empty counts as not set."""
    value = settings.get(key)
    return default if value is None or value == "" else value


def _seconds(value):
    if isinstance(value, str):
        found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*s?\s*", value)
        if not found:
            raise ValueError("statements.timeout: %r" % value)
        return float(found.group(1))
    return float(value)


def read(settings):
    banks = _given(settings, "statements.banks", [])
    if isinstance(banks, str):
        banks = [bank.strip() for bank in banks.split(",") if bank.strip()]
    return Settings(url=settings["portal.url"], banks=list(banks),
                    days=int(_given(settings, "statements.lookback_days", 3)),
                    timeout=_seconds(_given(settings, "statements.timeout", 10)))

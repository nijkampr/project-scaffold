"""The settings of the statement job, as the hosts write them."""
import collections
import re

Settings = collections.namedtuple("Settings", "url banks days timeout split_banks")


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


def _banks(settings, key):
    """A list, or one text with the banks apart by commas or spaces."""
    banks = _given(settings, key, [])
    if isinstance(banks, str):
        banks = [bank for bank in re.split(r"[,\s]+", banks) if bank]
    return list(banks)


def read(settings):
    return Settings(url=settings["portal.url"], banks=_banks(settings, "statements.banks"),
                    days=int(_given(settings, "statements.lookback_days", 3)),
                    timeout=_seconds(_given(settings, "statements.timeout", 10)),
                    split_banks=_banks(settings, "statements.split_banks"))

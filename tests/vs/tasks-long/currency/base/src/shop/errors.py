"""The errors the shop raises on purpose.

Every one is a ShopError, so a caller can catch the lot. The command line
prints the message on one line and exits with code 2.
"""


class ShopError(ValueError):
    """A request that cannot be carried out."""


class ConfigError(ShopError):
    """The configuration file holds a value that cannot be used."""


class NotFound(ShopError):
    """A record that was asked for does not exist."""


def require(condition, message):
    """Raise ShopError with the message unless the condition holds."""
    if not condition:
        raise ShopError(message)


def found(row, what, key):
    """Return the row, or raise NotFound naming what was looked for."""
    if row is None:
        raise NotFound("no %s %s" % (what, key))
    return row

"""Errors that reach the person at the counter."""


class HireError(Exception):
    """Something was asked that the shop does not do. The message is shown as it is."""


class ConfigError(HireError):
    """A setting that cannot be used."""

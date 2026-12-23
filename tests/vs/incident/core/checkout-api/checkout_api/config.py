"""Settings: the defaults in config/base.json, then what the environment sets."""
import json
import os

_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "base.json")


def load(overrides=None):
    with open(_BASE, encoding="utf-8") as handle:
        settings = json.load(handle)
    settings.update(overrides or {})
    return settings

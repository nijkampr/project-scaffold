"""Settings: the defaults in config/base.json, then config/env/<APP_ENV>.json, then what the host overrides."""
import json
import os

_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config")


def _read(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load(overrides=None, environment=None, root=_ROOT):
    settings = _read(os.path.join(root, "base.json"))
    environment = environment or os.environ.get("APP_ENV", "dev")
    settings.update(_read(os.path.join(root, "env", "%s.json" % environment)))
    settings.update(overrides or {})
    return settings

#+ 2025-09-24 settings: an unknown key in a file is a mistake
def unknown(settings, root=_ROOT):
    return sorted(set(settings) - set(_read(os.path.join(root, "base.json"))))
#-

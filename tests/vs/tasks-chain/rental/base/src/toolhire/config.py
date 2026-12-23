"""The settings, read from an INI file. See docs/config.md."""
import configparser

from toolhire.errors import ConfigError


class Config:
    def __init__(self, shop_name, late_percent, grace_days):
        self.shop_name = shop_name
        self.late_percent = late_percent
        self.grace_days = grace_days


def _whole(parser, section, key, default, low, high):
    text = parser.get(section, key, fallback=str(default))
    try:
        value = int(text)
    except ValueError:
        raise ConfigError("%s.%s: not a whole number: %r" % (section, key, text))
    if not low <= value <= high:
        raise ConfigError("%s.%s: must be from %d to %d" % (section, key, low, high))
    return value


def load(path):
    """Read and check the file. A missing path gives the defaults."""
    parser = configparser.ConfigParser(interpolation=None)
    if path is not None:
        try:
            with open(path, encoding="utf-8") as handle:
                parser.read_file(handle)
        except (OSError, configparser.Error) as error:
            raise ConfigError("cannot read the config file: %s" % error)
    name = parser.get("shop", "name", fallback="Tool Hire").strip()
    if not name:
        raise ConfigError("shop.name: empty")
    return Config(name, _whole(parser, "late", "percent", 150, 100, 500), _whole(parser, "late", "grace_days", 0, 0, 14))

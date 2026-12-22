"""The configuration file.

It is an INI file. Every key the shop knows is in KEYS below with its default
and the function that checks it. A key or a section that is not known is
refused, so a typing mistake does not pass unnoticed.
"""
import configparser
import re
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from .errors import ConfigError, ShopError
from .money import SHOP_CURRENCY, parse_amount, parse_fixed, parse_percent

_CODE = re.compile(r"^[A-Z]{3}$")


def _text(value):
    if not value:
        raise ShopError("must not be empty")
    if len(value) > 80:
        raise ShopError("longer than 80 characters")
    return value


def _free_text(value):
    if len(value) > 200:
        raise ShopError("longer than 200 characters")
    return value


def _whole(low, high):
    def parse(value):
        if not value.isdigit():
            raise ShopError("not a whole number: %r" % value)
        number = int(value)
        if number < low or number > high:
            raise ShopError("must be from %d to %d" % (low, high))
        return number
    return parse


def _currencies(value):
    """Comma separated currency codes; EUR is always possible and not kept."""
    if value == "":
        return ()
    codes = [part.strip() for part in value.split(",")]
    for code in codes:
        if _CODE.match(code) is None:
            raise ShopError("not a currency code: %r" % code)
    return tuple(code for code in dict.fromkeys(codes) if code != SHOP_CURRENCY)


def _optional_amount(value):
    if value == "":
        return None
    return parse_amount(value)


# (section, key) -> (attribute of Config, default as text, parser)
KEYS = {
    ("shop", "name"): ("shop_name", "tallyshop", _text),
    ("shop", "address"): ("shop_address", "", _free_text),
    ("tax", "vat_rate"): ("vat_bp", "21", parse_percent),
    ("payment", "days"): ("payment_days", "30", _whole(0, 365)),
    ("shipping", "fee"): ("shipping_fee_cents", "0", parse_amount),
    ("shipping", "free_above"): ("free_above_cents", "", _optional_amount),
    ("returns", "window_days"): ("return_window_days", "0", _whole(0, 365)),
    ("documents", "reminder_days"): ("reminder_days", "7", _whole(1, 90)),
    ("documents", "footer"): ("document_footer", "", _free_text),
    ("stock", "reorder_level"): ("reorder_level", "0", _whole(0, 1000000)),
    ("stock", "order_up_to"): ("order_up_to", "0", _whole(0, 1000000)),
    ("sales", "currencies"): ("currencies", "", _currencies),
}

# A section whose keys are currency codes instead of fixed names.
RATE_SECTION = "fx"


@dataclass
class Config:
    """The checked values of a configuration file."""

    shop_name: str = "tallyshop"
    shop_address: str = ""
    vat_bp: int = 2100
    payment_days: int = 30
    shipping_fee_cents: int = 0
    free_above_cents: Optional[int] = None
    reminder_days: int = 7
    return_window_days: int = 0
    document_footer: str = ""
    reorder_level: int = 0
    order_up_to: int = 0
    currencies: Tuple[str, ...] = ()
    fx_ppm: Dict[str, int] = field(default_factory=dict)


def _parser():
    parser = configparser.ConfigParser(interpolation=None, default_section="\0")
    parser.optionxform = str  # keep currency codes as they are written
    return parser


def _read(path):
    parser = _parser()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            parser.read_file(handle)
    except OSError as error:
        raise ConfigError("cannot read config %s: %s" % (path, error.strerror))
    except (configparser.Error, UnicodeDecodeError) as error:
        first_line = str(error).splitlines()[0]
        raise ConfigError("config %s is not a valid INI file: %s" % (path, first_line))
    return parser


def _rate(code, value):
    name = "%s.%s" % (RATE_SECTION, code)
    if _CODE.match(code) is None:
        raise ConfigError("%s: a currency code is three capital letters" % name)
    if code == SHOP_CURRENCY:
        raise ConfigError("%s: the shop currency has no rate" % name)
    try:
        ppm = parse_fixed(value, 6)
    except ShopError as error:
        raise ConfigError("%s: %s" % (name, error))
    if ppm <= 0:
        raise ConfigError("%s: a rate must be above zero" % name)
    return ppm


def _check_known(parser):
    sections = {section for section, _ in KEYS}
    for section in parser.sections():
        if section == RATE_SECTION:
            continue
        if section not in sections:
            raise ConfigError("unknown section: %s" % section)
        for key in parser.options(section):
            if (section, key) not in KEYS:
                raise ConfigError("unknown key: %s.%s" % (section, key))


def load(path):
    """Read and check a configuration file, or raise ConfigError."""
    parser = _read(path)
    _check_known(parser)
    values = {}
    for (section, key), (attribute, default, parse) in KEYS.items():
        text = parser.get(section, key, fallback=default).strip()
        try:
            values[attribute] = parse(text)
        except ShopError as error:
            raise ConfigError("%s.%s: %s" % (section, key, error))
    rates = {}
    if parser.has_section(RATE_SECTION):
        for code in parser.options(RATE_SECTION):
            rates[code] = _rate(code, parser.get(RATE_SECTION, code).strip())
    for code in values["currencies"]:
        if code not in rates:
            raise ConfigError("sales.currencies: %s has no rate under [%s]" % (code, RATE_SECTION))
    return Config(fx_ppm=rates, **values)

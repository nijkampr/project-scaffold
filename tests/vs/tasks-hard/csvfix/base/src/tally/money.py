"""Text to whole cents. See docs/money.md."""
import re

_AMOUNT = re.compile(r"(\d+)(?:[.,](\d+))?$")


def parse_cents(text):
    s = text.strip()
    if "," in s and "." in s:
        raise ValueError("amount %r is not a plain number" % text)
    m = _AMOUNT.match(s)
    if not m:
        raise ValueError("amount %r is not a plain number" % text)
    whole, frac = m.group(1), m.group(2) or ""
    cents = int(whole) * 100
    if frac:
        digits = int(frac[:2].ljust(2, "0"))
        cents += digits
        if len(frac) > 2 and frac[2] >= "5":
            cents += 1
    return cents

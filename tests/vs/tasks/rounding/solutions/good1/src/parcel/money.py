"""Money is whole cents. See docs/rules.md."""

import math


def round_half_up(num, den):
    """num / den as a whole number, halves up. Integers only, den positive."""
    return (2 * num + den) // (2 * den)


def fmt(cents):
    sign = "-" if cents < 0 else ""
    c = abs(cents)
    return "%s%d.%02d" % (sign, c // 100, c % 100)

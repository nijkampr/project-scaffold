"""The code of a card, as somebody types it in."""
import re


def card_of(typed):
    """The card a typed code means, or None when there is nothing to go by."""
    digits = re.sub(r"\D", "", typed)
    if not digits:
        return None
    return "GC-%06d" % int(digits)

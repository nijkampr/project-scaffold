"""Small checks on what is typed, shared by the store modules."""
from toolhire.errors import HireError


def name(text, what):
    """A name with something in it, spaces at the ends taken off."""
    text = (text or "").strip()
    if not text:
        raise HireError("%s needs a name" % what)
    return text


def positive(value, what):
    if value <= 0:
        raise HireError("%s must be more than zero" % what)
    return value


def not_negative(value, what):
    if value < 0:
        raise HireError("%s cannot be less than zero" % what)
    return value


def one_of(value, choices, what):
    if value not in choices:
        raise HireError("%s must be one of: %s" % (what, ", ".join(choices)))
    return value

"""The till: what should be in it and what the difference with a count means."""
from toolhire.errors import HireError

KINDS = ("float", "sale", "expense", "to_bank", "correction")
OUTGOING = ("expense", "to_bank")

# Coins and notes, largest first, in cents.
PIECES = (50000, 20000, 10000, 5000, 2000, 1000, 500, 200, 100, 50, 20, 10, 5)


def signed(kind, cents):
    """Money that leaves the till counts below zero."""
    return -cents if kind in OUTGOING else cents


def expected(opening, entries):
    """What the till should hold: what was left at the last close, plus every entry since."""
    return opening + sum(signed(kind, cents) for kind, cents in entries)


def verdict(difference):
    if difference == 0:
        return "agrees"
    return "over" if difference > 0 else "short"


def count_total(pieces):
    """The total of a count given as {value of the piece in cents: how many}."""
    return sum(value * number for value, number in pieces.items())


def parse_pieces(texts):
    """"5000x3" is three notes of fifty. Returns {value: number}."""
    found = {}
    for text in texts:
        value, _, number = text.partition("x")
        if not (value.isdigit() and number.isdigit()) or int(value) not in PIECES:
            raise HireError("not a coin or note with a count (like 500x3, in cents): %r" % text)
        found[int(value)] = found.get(int(value), 0) + int(number)
    return found

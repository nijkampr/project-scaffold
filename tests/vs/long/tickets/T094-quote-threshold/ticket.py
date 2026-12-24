KIND = "build"
DEPENDS = ("T093",)
TITLE = "Show the free shipping threshold on the quote"
TEXT = """
The order page wants to say "free shipping from ...". Add `pricing.free_from(market)`: the amount from which goods
ship free, what `pricing.FREE_FROM` says and 10000 for a market without one of its own, the same figure shipping is
charged by. A quote without problems carries it as `free_from_minor`. A refused quote stays as it is.
"""
CHANGELOG = {"checkout-api": "quote: a quote says from which amount goods ship free"}

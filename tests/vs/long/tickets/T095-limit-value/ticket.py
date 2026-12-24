KIND = "build"
DEPENDS = ("T093",)
TITLE = "Tell the shopper which limit they hit"
TEXT = """
Support counts this as a bug: an order outside what a market takes is refused with "too small" or "too large" and
nothing says where the limit is, so shoppers try again and again. A refused quote of `quote.quote` also has
`limit_minor`: the smallest order of the market when it was too small, the largest when it was too large. A quote
without problems has no such key.
"""
CHANGELOG = {"checkout-api": "quote: a refusal names the limit that was crossed"}

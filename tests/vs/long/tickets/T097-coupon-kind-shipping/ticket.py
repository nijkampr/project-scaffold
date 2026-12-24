KIND = "build"
TITLE = "A coupon kind that makes shipping free"
TEXT = """
Marketing wants a code that takes the post off and nothing else. `coupons.discount` keeps "fixed" and "percent" as
they are and gets the kind "shipping", which takes 0 off the goods. `pricing.breakdown` gets `free_shipping=False`;
with True no post is charged, goods and tax are worked out as always.

While there: finance does not want a percent code to take more than half. Its value is in basis points (1000 is 10%),
and `discount(kind, value, total_minor, settings=None)` counts a percent value above the new setting
`coupons.max_percent_points`, 5000 to start with, as that setting. `settings` is what `config.load()` gives; without
it the configured value holds all the same. Put the new key right after "provider.max_attempts". Fixed amounts have
no such limit.
"""
CHANGELOG = {"checkout-api": "coupons: a code can make shipping free, and a percent code takes at most half"}

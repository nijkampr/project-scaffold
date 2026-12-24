KIND = "build"
TITLE = "Release the coupon when a payment is cancelled, once"
DEPENDS = ("T081",)
TEXT = """
A cancelled payment should give the shopper's coupon back, exactly once, however often the cancel reaches us.
`coupons.release(conn, order_id)` returns the number of uses it gave back: each code the order used gets one use
back the first time, and calling it again for the same order gives 0 and changes nothing. Keep what was released in a
new table `coupon_releases(code, order_id)`. A released use counts as not used: when the same order redeems the code
again, it takes a use again as the first time, and can be released again later.
"""
CHANGELOG = {"checkout-api": "coupons: a cancelled order gives its code back once, and the use stays on file"}

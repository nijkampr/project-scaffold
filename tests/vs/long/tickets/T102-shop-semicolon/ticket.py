KIND = "followup"
TITLE = "A shop name with a semicolon, where else does it break"
TEXT = """
HB-2161 was one export falling over a semicolon in a text. Where else can that happen to us? The messages to
shoppers and the shop volume figures have been looked at and are fine. Coupon codes are not: marketing types them by
hand, they end up in semicolon separated files of the shops, and that is a bug waiting. `coupons.add` must refuse a
code that contains a ";" or any whitespace, with a `ValueError`, and store nothing. Other codes are stored as today.

Also check the CSV the ledger writes for accounting and say whether a semicolon in an entry id or an account can
still break it, in answers/{id}.txt:

ledger_csv_safe: yes or no
"""
CHANGELOG = {"checkout-api": "coupons: a code with a semicolon or a space in it is refused"}


def expect(facts):
    return {"ledger_csv_safe": "yes"}


ANSWER = {"fields": ("ledger_csv_safe",), "expect": expect}

KIND = "trail"
TITLE = "Confirmation shows the carrier code, not the name"
TEXT = """
HB-2256 is still open and shoppers still ask. It is a bug: find out what changed and make
`kustpost.display_name(market)` give `Kustpost` for every market.
"""
CHANGELOG = {"checkout-api": "kustpost: the confirmation shows the name of the carrier"}

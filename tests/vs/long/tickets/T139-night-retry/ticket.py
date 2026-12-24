KIND = "build"
TITLE = "Try a failed authorisation a few more times at night"
DEPENDS = ("T061", "T066")
TEXT = """
The provider has short slow spells at night, and a payment we give up on then stays given up until the shopper comes
back. Try a few more times between 00:00 and 06:00 UTC, so in the hours 0 to 5.

There is a new setting, `provider.night_attempts`: the extra attempts at night, 1 by default. Add
`provider.attempts_for(settings, hour)`: how often one payment is tried when the hour (0 to 23, UTC) is that. By day
that is `provider.max_attempts`, at night the extra ones come on top, and one payment is never tried more often than
the provider allows, whatever the settings say. `provider.authorise` goes by it, with the hour it is now.
"""
CHANGELOG = {"checkout-api": "provider: more attempts between 00:00 and 06:00 UTC, within what the provider allows"}

KIND = "build"
TITLE = "Hide a bank that is down"
TEXT = """
When a bank has an outage, shoppers who pick it for an instant payment just fail. Whoever is on duty should be able
to take it off the list without a release.

Add a setting `instant.down` in checkout's `config/base.json`, a list of bank names that is empty by default, and
`instant.offered(market, settings)`: the banks of the market without those in `settings["instant.down"]`, in their
usual order.
"""
CHANGELOG = {"checkout-api": "instant: a bank that is down can be taken off the list by a setting"}

KIND = "build"
TITLE = "Cancel orders that never got a provider answer"
TEXT = """
Some orders are accepted and then nothing happens: the provider never answers and they stay `new` for good.

Add `sweeper.cancel_unanswered(conn, now, settings)` in checkout. It cancels the orders that are still `new` and older
than `sweeper.age_seconds` (by `created_at`). It sets them to `cancelled`, returns their ids, and writes a warning for each that starts
`order cancelled unanswered order=<id>`. Orders that are `pending` are never touched, however old: there the money may
be on its way.
"""
CHANGELOG = {"checkout-api": "sweeper: orders the provider never answered about are cancelled"}

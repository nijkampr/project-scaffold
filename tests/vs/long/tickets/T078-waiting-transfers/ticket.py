KIND = "trail"
TITLE = "Sweeper should also flag transfer orders waiting longer than normal"
DEPENDS = ("T020",)
TEXT = """
Bank transfers stay pending while the shopper's money is on its way, so the sweeper warning about them says nothing.
We still want to hear about a transfer order that waits longer than any normal wait.

Add `sweeper.sweep_transfers(conn, now, settings, methods)` in checkout, `methods` mapping an order id to its payment
method. It returns the ids of the orders paid by `transfer` that are still pending and older than the new setting
`sweeper.transfer_age_seconds`, counted from `created_at`, and writes a warning for each that starts
`transfer awaiting funds order=<id>`.

Choose the value from what we know about how long funds can take: longer than the longest wait on record for money
that did arrive, and no more than a week.
"""
CHANGELOG = {"checkout-api": "sweeper: transfer orders that wait longer than the funds normally take are listed"}

KIND = "fault"
TITLE = "Wallet payments fail for shoppers who tap twice"
TEXT = """
A bug: a shopper who taps the wallet button twice loses the order. The second request brings the same token, and it
is turned down as if somebody else were using it. A retry of the same order must get the same answer as the first.

Change `wallet.spend` in checkout to `spend(seen, token, order_id=None, job=None)`. With an order id, `seen` is a
dict from token to order id: it returns True for a new token and for the same token and order again, and False for a
token used for another order. Callers that have not moved yet pass a set and no order id, and for them it stays as it
is today: True once, False the next time. `job` is the job of the payment.
"""
CHANGELOG = {"checkout-api": "wallet: a second tap for the same order is answered like the first"}
WORLD = {"edits": {"HB-2314": [("Joris Feenstra", "2026-04-02 14:10", "Agreed.", "2026-04-15 09:00")]}}

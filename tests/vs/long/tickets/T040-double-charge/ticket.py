KIND = "fault"
TITLE = "Shoppers were charged twice during a slow spell"
TEXT = """
Support has shoppers who paid once and see the amount taken twice, all from the days the provider was slow. Find out
why in prod and fix it.

A request that times out is tried again. What the provider needs to see that it is the same payment is a key that does
not change: `provider.authorise` must pass the payment as `key` on every attempt, `call(payment, timeout=..., key=...)`.
How often we try and how long we wait stay as they are.
"""
CHANGELOG = {"checkout-api": "provider: every attempt of a payment carries the same idempotency key"}

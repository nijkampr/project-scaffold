KIND = "build"
TITLE = "Make the fraud attempt limit configurable"
TEXT = """
The check on too many payment attempts has its limit of 5 written into the code, and fraud wants to tighten it
without a release. Add the setting `risk.max_attempts`, 5, to checkout. `risk.decide(amount_minor, usual_minor,
attempts, now, settings=None)` uses it: more recent attempts than the limit are refused with `attempts`, as many as
the limit still pass. Without settings, or without the key, it behaves as today.
"""
CHANGELOG = {"checkout-api": "risk: the limit on payment attempts is the setting risk.max_attempts"}

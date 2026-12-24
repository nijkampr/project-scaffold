KIND = "fault"
TITLE = "Refunds in other currencies are a cent off"
TEXT = """
Finance finds that some refunds in other currencies do not cancel the payment they belong to: one cent is left over.
The payments themselves are booked right. Find the cause and fix it, this is a bug: `fx.convert` has to round a
negative amount as the mirror image of the positive one, so that `convert(-x, ...)` is always `-convert(x, ...)`, and
positive amounts come out as they do today.
"""
CHANGELOG = {"ledger-service": "fx: a negative amount is rounded as the mirror of the positive one"}

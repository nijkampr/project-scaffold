KIND = "build"
TITLE = "The refund message lists the lines returned"
TEXT = """
Shoppers who send back part of an order want to see in the message which articles the money is for. Make it
`notifications.refunded(order_id, amount_minor, lines=())`. `lines` are the returned lines as the return desk records
them: one dict per line with at least `sku`, and for parcels that came back by post also `sender` and `address`, who
sent it and from where. The message gets `lines`: the skus, in the order given, an empty list when there are none.
The rest of the message stays, and callers that pass only the order and the amount keep working.
"""
CHANGELOG = {"checkout-api": "notifications: a refund message names the articles that were returned"}

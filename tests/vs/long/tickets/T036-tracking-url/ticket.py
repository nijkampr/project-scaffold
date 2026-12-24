KIND = "build"
TITLE = "Snelvoet tracking in the message"
TEXT = """
Shoppers keep asking support where their parcel is, while Snelvoet and Bezorgbij both have a tracking code we could
send them.

Add `notifications.tracking(order_id, job, carrier_module, sequence)` in checkout. It returns
`{"template": "tracking", "order": order_id, "code": code}`, where code is what `carrier_module.tracking(sequence)`
gives, so that each carrier keeps its own shape. When it does, the service writes a line that begins
`message queued template=tracking order=<id>` to the "notify" logger.
"""
CHANGELOG = {"checkout-api": "notifications: a message with the tracking code of the carrier"}

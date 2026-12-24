KIND = "build"
TITLE = "Shipping cost per parcel on the confirmation"
TEXT = """
When an order comes in several parcels, the confirmation is to show what each of them costs to send.

Add `notifications.shipping_parts(shipping_minor, parcels)` in checkout: a list of `parcels` amounts in minor units,
the shipping cost divided as `money.split` divides with equal weights.
"""
CHANGELOG = {"checkout-api": "notifications: the shipping cost can be shown per parcel"}

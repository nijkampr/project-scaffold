KIND = "build"
TITLE = "Kustpost confirmations show the parcel count"
TEXT = """
A large Kustpost order comes in several parcels, often on different days, and shoppers write in that half of it got
lost. The confirmation should say how many parcels to expect.

Add `notifications.shipped(order_id, carrier, item_count)` in checkout. It returns
`{"template": "shipped", "order": order_id, "carrier": carrier, "parcels": n}`. For `kustpost`, n is the number of
parcels Kustpost prints labels for with that many items. Every other carrier gets 1.
"""
CHANGELOG = {"checkout-api": "notifications: the shipped message of a Kustpost order says how many parcels come"}

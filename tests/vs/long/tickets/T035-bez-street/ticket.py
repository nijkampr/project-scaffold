KIND = "build"
TITLE = "Bezorgbij labels need the house addition"
TEXT = """
A bug that costs us parcels: the Bezorgbij label drops the addition of the house number, so evening couriers ring
at 12 when the parcel is for 12 B.

The address line of `bezorgbij.label(order_id, address)` has to read `street number addition`, with single spaces,
like `Kade 12 B`. An empty addition is left out, `Kade 12`. The other lines of the label stay as they are.
"""
CHANGELOG = {"checkout-api": "bezorgbij: the label carries the addition of the house number"}

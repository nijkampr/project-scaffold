"""Pakjesmaat: lockers. Size is limited by the number of articles."""

#+ 2025-07-21 pakjesmaat: lockers take a few small articles
LOCKER_LIMIT = 6


def accepts(market, weight_grams, item_count):
    return market in ("nl", "de") and weight_grams <= 8000 and item_count <= LOCKER_LIMIT
#-

#+ 2025-08-11 pakjesmaat: the label names the locker
def label(order_id, address):
    if "pickup_point" not in address:
        raise ValueError("pakjesmaat delivers to a locker only")
    return ["PAKJESMAAT", address["pickup_point"], address["postcode"], order_id[-6:]]
#-

#+ 2025-12-08 pakjesmaat: a parcel waits seven days in a locker
def pickup_deadline(delivered_day, days=7):
    return delivered_day + days
#-

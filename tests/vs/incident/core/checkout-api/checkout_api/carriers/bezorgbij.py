"""Bezorgbij: evening delivery, small parcels only."""

#+ 2025-05-12 bezorgbij: evening delivery
def accepts(market, weight_grams, item_count):
    return market == "nl" and weight_grams <= 10000 and item_count <= 20
#-

#+ 2025-06-30 bezorgbij: a label needs the street
def label(order_id, address):
    if not address.get("street"):
        raise ValueError("bezorgbij needs a street")
    return ["BEZORGBIJ EVENING", "%s %d" % (address["street"], address["number"]), address["postcode"]]
#-

#+ 2025-11-25 bezorgbij: the evening window
def window(hour):
    return "17-22" if hour < 14 else "next day 17-22"
#-

#+ 2026-02-18 bezorgbij: tracking with a check digit
def tracking(sequence):
    check = sum(int(d) for d in str(sequence)) % 10
    return "BB-%08d-%d" % (sequence, check)
#-

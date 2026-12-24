"""Kustpost: the large parcels nobody else takes."""

#+ 2025-08-18 kustpost: large baskets
def accepts(market, weight_grams, item_count):
    return weight_grams <= 30000 and market in ("nl", "be", "de", "fr")
#-

#+ 2025-09-08 kustpost: more than one parcel for a large basket
def parcels(item_count, per_parcel=25):
    return max(1, (item_count + per_parcel - 1) // per_parcel)
#-

#+ 2025-10-13 kustpost: a label per parcel
def label(order_id, address, item_count=1):
    count = parcels(item_count)
    return [["KUSTPOST", address["postcode"], "%d/%d" % (n, count), order_id[-8:]] for n in range(1, count + 1)]
#-

#+ 2026-03-03 kustpost: the name shown in the confirmation
def display_name(market):
    return "kustpost_%s_2" % market
#-

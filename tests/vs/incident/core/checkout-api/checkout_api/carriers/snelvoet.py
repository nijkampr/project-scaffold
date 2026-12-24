"""Snelvoet: home delivery in the Low Countries."""

#+ 2025-04-28 snelvoet: home delivery up to twenty three kilo
def accepts(market, weight_grams, item_count):
    return market in ("nl", "be") and weight_grams <= 23000
#-

#+ 2025-06-02 snelvoet: label lines
def label(order_id, address):
    return ["SNELVOET", address["postcode"], "%d%s" % (address["number"], address["addition"]), order_id[-8:]]
#-

#+ 2025-09-30 snelvoet: tracking codes start with SV
def tracking(sequence):
    return "SV%010d" % sequence
#-

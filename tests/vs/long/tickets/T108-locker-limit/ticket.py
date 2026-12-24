KIND = "build"
TITLE = "Apply the carrier's current locker limit to NL and DE"
DEPENDS = ("T047",)
TEXT = """
Pakjesmaat keeps sending parcels back to us, or we hold some back that it would take. Make
`pakjesmaat.accepts(market, weight_grams, item_count, on=None)` use the limit on the number of articles that the carrier
actually holds us to, for NL and for DE, on the day `on` (a `datetime.date`, today when it is left out). Weight and the
markets it delivers in stay as they are. A limit that runs until a day is over on that day: what
comes after it holds already.
"""
CHANGELOG = {"checkout-api": "pakjesmaat: the locker limit of each market as the carrier applies it on the day"}

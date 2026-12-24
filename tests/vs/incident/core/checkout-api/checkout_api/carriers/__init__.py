"""One adapter per carrier: what it can carry and how its label and tracking look."""
from checkout_api.carriers import bezorgbij, kustpost, pakjesmaat, snelvoet

CARRIERS = {"snelvoet": snelvoet, "bezorgbij": bezorgbij, "pakjesmaat": pakjesmaat, "kustpost": kustpost}


def offered(market, weight_grams, item_count):
    return tuple(sorted(name for name, module in CARRIERS.items() if module.accepts(market, weight_grams, item_count)))

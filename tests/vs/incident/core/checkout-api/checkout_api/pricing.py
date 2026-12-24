"""What the shopper pays: basket, discount, shipping and tax."""
from checkout_api import basket, money

#+ 2025-05-20 pricing: tax per market
TAX_BASIS_POINTS = {"nl": 2100, "be": 2100, "de": 1900, "fr": 2000, "es": 2100, "it": 2200}


def tax_included(minor, market):
    """The tax inside a gross amount."""
    rate = TAX_BASIS_POINTS.get(market, 2100)
    return (minor * rate + (10000 + rate) // 2) // (10000 + rate)
#-

#+ 2025-07-08 pricing: shipping by weight step
STEPS = ((2000, 495), (10000, 795), (23000, 1295))


def shipping(weight_grams):
    for limit, price in STEPS:
        if weight_grams <= limit:
            return price
    raise ValueError("too heavy for one parcel")
#-

#+ 2025-10-21 pricing: free shipping above a threshold per market
FREE_FROM = {"nl": 5000, "be": 6000, "de": 6000}


def shipping_for(market, goods_minor, weight_grams):
    if goods_minor >= FREE_FROM.get(market, 10000):
        return 0
    return shipping(weight_grams)
#-

#+ 2026-01-07 pricing: one breakdown for the page and the receipt
def breakdown(lines, market, discount_minor=0):
    goods = basket.total(lines)
    paid_goods = max(0, goods - discount_minor)
    post = shipping_for(market, paid_goods, basket.weight(lines))
    gross = paid_goods + post
    return {"goods": goods, "discount": goods - paid_goods, "shipping": post, "gross": gross,
            "tax": tax_included(gross, market), "text": money.display(gross)}
#-

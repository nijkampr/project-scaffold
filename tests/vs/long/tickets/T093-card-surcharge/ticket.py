KIND = "build"
TITLE = "Card surcharge goes to 35 cent for every shop from 1 June"
DEPENDS = ("T018",)
TEXT = """
Finance: cards cost us more, so from 1 June 2026 the card surcharge goes from 25 to 35 cent, for every shop. Make it
`quote.quote(market, method, amount_minor, shop=None, on=None)`: `shop` is the shop id, like `harbor-books`, and `on`
is the day of the order as "YYYY-MM-DD". Before 1 June 2026 a card costs 25, from that day on 35. A call that passes
no day gets the new price, 35: the order page always passes the day, and everything else that asks is putting a price
list together. The other ways of paying cost what they cost today.
"""
CHANGELOG = {"checkout-api": "quote: the card surcharge is 35 cent from 1 June 2026"}

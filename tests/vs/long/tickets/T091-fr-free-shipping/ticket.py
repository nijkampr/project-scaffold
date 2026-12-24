KIND = "dive"
TITLE = "What did sales promise for free shipping in FR"
TEXT = """
French shops are asking when the free shipping they were promised starts. Find what was agreed and build it in
`pricing.FREE_FROM`: goods for that amount or more ship free in `fr`, the amount itself included. The other markets
stay as they are.
"""
CHANGELOG = {"checkout-api": "pricing: free shipping in fr from the amount sales agreed"}
WORLD = {"tickets": [{
    "id": "HB-2330", "type": "task", "status": "open", "title": "Free shipping offer for the French shops",
    "created": "2026-04-28 10:15", "updated": "2026-05-19 16:40", "links": [],
    "body": "Sales wants an offer for the French shops before the summer: free shipping above an order amount.",
    "comments": [
        ["Joris Feenstra", "2026-04-28 10:30",
         "Opening figure for the talks: free from 60,00, the same as Belgium and Germany."],
        ["Mirela Dobre", "2026-05-06 14:05",
         "Is that on the goods before or after a discount code? And who carries the post below it?"],
        ["Joris Feenstra", "2026-05-19 16:40",
         "Agreed with the French shops today: free from 75,00, not 60,00, because of the carrier price there. On the "
         "goods after any discount, as in the other markets."]]}]}

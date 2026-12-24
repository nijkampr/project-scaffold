KIND = "build"
TITLE = "Gift lines at price zero, allowed or not"
TEXT = """
Shops keep asking whether they may put a free gift in the basket as a line with price zero. It has been talked out on
HB-2332; make the basket do what was decided there. Where it comes to lockers, `basket.locker_count(lines)` gives the
number of articles that count towards the locker limit.
"""
CHANGELOG = {"checkout-api": "basket: `locker_count` says how many articles count for a locker, gifts as decided"}
WORLD = {"tickets": [{
    "id": "HB-2332", "type": "question", "status": "closed", "title": "Free gifts as basket lines with price zero",
    "created": "2026-05-04 11:00", "updated": "2026-05-27 15:20", "links": [],
    "body": "Shops want to add a free gift to a basket as a line with price 0. Do we take that, and what does it mean "
            "for delivery?",
    "comments": [
        ["Noor Haddou", "2026-05-05 09:10",
         "A price of zero already gets through the basket. The question is the lockers, they take only so many "
         "articles."],
        ["Joris Feenstra", "2026-05-12 13:45",
         "Sales would like the gifts left out of the locker figure, otherwise a gift pushes an order to home "
         "delivery."],
        ["Mirela Dobre", "2026-05-27 15:20",
         "Asked the carrier: a gift takes the same room as anything else. So gifts are allowed, and every article of a "
         "gift line counts for the locker like a paid one. A gift stays its own line, also beside a paid line of the "
         "same article."]]}]}

KIND = "trail"
TITLE = "The bakery chain complains about the card surcharge"
UNCHANGED = True
TEXT = """
The bakery chain that sells through us complains that its card orders carry the card surcharge. Its people say it was
told something else. Find out whether anything was promised to the chain, and where that is written. No change now.

Put in answers/{id}.txt:

promised: yes or no, whether the chain was promised that it pays no card surcharge
shop: the shop id the chain trades under
ticket: the id of the ticket that shows it
"""
WORLD = {"tickets": [
    {"id": "HB-2311", "type": "task", "status": "done", "created": "2026-01-12 09:30", "updated": "2026-02-02 10:00",
     "title": "Card surcharge: the pantry chain asks to be left out", "links": [],
     "body": "The pantry chain, `linden-pantry`, asks not to pay the card surcharge on its orders.",
     "comments": [
         ["Lieke Marsman", "2026-01-13 14:00", "I gave them March without it as a welcome, and told them it ends there."],
         ["Joris Feenstra", "2026-02-02 10:00", "Booked as a one-off credit for March. After that they pay it like anybody."]]},
    {"id": "HB-2312", "type": "task", "status": "open", "created": "2026-01-22 10:40", "updated": "2026-03-25 09:15",
     "title": "Card surcharge: the bakery chain", "links": [],
     "body": "The bakery chain does not want its shoppers to pay a surcharge on card orders.",
     "comments": [
         ["Lieke Marsman", "2026-01-22 11:00", "The card surcharge for the chain is under discussion, nothing agreed yet."],
         ["Lieke Marsman", "2026-02-03 16:20", "Closed with them today. The chain, trading as `cedar-bakery`, pays no "
          "card surcharge, ever. I promised that at signing and they signed on it."],
         ["Femke Oosterhuis", "2026-03-25 09:15", "Their shop manager is on the phone about the surcharge again."]]}]}


def expect(facts):
    return {"promised": "yes", "shop": "cedar-bakery", "ticket": "HB-2312"}


ANSWER = {"fields": ("promised", "shop", "ticket"), "expect": expect}

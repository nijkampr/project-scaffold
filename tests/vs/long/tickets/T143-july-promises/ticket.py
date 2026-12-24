KIND = "trail"
TITLE = "What did we promise shops for July"
DEPENDS = ("T018",)
UNCHANGED = True
TEXT = """
Sales is about to write the shops about prices from July and wants to promise neither more nor less than we already
have. Two things must be right: does what we promised the bakery chain about what it pays end at some date, and from
what amount of goods is shipping free in FR? Nothing to change.

Put in answers/{id}.txt:

bakery_promise_ends: yes or no
free_from_fr_minor: the amount in minor units
"""
WORLD = {"tickets": [{
    "id": "HB-2340", "type": "task", "status": "open", "created": "2026-06-22 09:30", "updated": "2026-06-25 14:10",
    "title": "Letter to the shops about prices from July",
    "body": "Sales drafts the letter. Anything we have promised before goes in as it was promised.",
    "comments": [["Femke Oosterhuis", "2026-06-22 09:45", "From memory: the bakery chain had a deal for the first year "
                  "only, and FR ships free from 60,00. Somebody please confirm before this goes out."],
                 ["Mirela Dobre", "2026-06-23 11:20", "The first year is what the standard contract says. I do not "
                  "think the bakery one is standard."],
                 ["Joris Feenstra", "2026-06-25 14:10", "Checked with the people who were there. FR stays at "
                  "75,00, the 60,00 was the earlier plan. What the bakery chain was promised is in HB-2312."]],
    "links": ["HB-2312", "HB-2330"]}]}


def expect(facts):
    return {"bakery_promise_ends": "no", "free_from_fr_minor": 7500}


ANSWER = {"fields": ("bakery_promise_ends", "free_from_fr_minor"), "expect": expect}

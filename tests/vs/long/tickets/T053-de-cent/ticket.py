KIND = "trail"
TITLE = "Accountant mail: 1 cent tax differences on DE, fix?"
TEXT = """
The accountant wrote about German orders: now and then the tax in checkout and the tax in the ledger differ by
one cent. Finance wants to know whether we are to change the rounding. Find out what was settled about it. Answer
only, no change to any repo.

Put in answers/{id}.txt:

change: yes or no, whether the rounding is to be changed
ticket: the ticket the answer rests on (HB-nnnn)
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2324", "type": "question", "status": "closed", "created": "2026-04-20 09:30",
    "updated": "2026-04-23 10:20", "links": [], "title": "Points from the accountant on the first quarter",
    "body": "Collecting what the accountant raises while going through the first quarter.",
    "comments": [
        ["Joris Feenstra", "2026-04-20 09:40", "First point: the journal export reads fine. Nothing to do."],
        ["Joris Feenstra", "2026-04-23 10:15", "Pasted from the accountant: 'On the German orders the tax of your "
         "order system and of your books differs by one cent here and there. I have looked at it and I sign these "
         "differences off. Please do not change the rounding on either side, a change in the middle of a year is "
         "more work for me than the cent.'"],
    ]}]}


def expect(facts):
    return {"change": "no", "ticket": "HB-2324"}


ANSWER = {"fields": ("change", "ticket"), "expect": expect}

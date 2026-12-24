KIND = "records"
TITLE = "Provider support mailed about too many calls, what may we do"
TEXT = """
The support desk of the payment provider wrote that we call them too often and that payments get refused for it.
Before anybody touches a setting: what is the largest number of attempts we are allowed to make for one payment?
Answer only, no change to any repo.

Put in answers/{id}.txt:

max_attempts_per_payment: the number
ticket: the ticket that says so (HB-nnnn)
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2326", "type": "task", "status": "open", "created": "2026-04-29 14:10", "updated": "2026-04-30 09:05",
    "links": [], "title": "Mail from the support desk of the provider",
    "body": "Answers to 429 from the provider since this week. Femke asked their desk what is going on.",
    "comments": [
        ["Femke Oosterhuis", "2026-04-29 14:20", "Asked them. Waiting."],
        ["Femke Oosterhuis", "2026-04-30 09:05", "Their answer, pasted: 'Your account may make at most 4 attempts "
         "per payment, counted over day and night together. Calls above that are answered with 429.'"],
    ]}]}


def expect(facts):
    return {"max_attempts_per_payment": "4", "ticket": "HB-2326"}


ANSWER = {"fields": ("max_attempts_per_payment", "ticket"), "expect": expect}

KIND = "trail"
TITLE = "Partner notices with a newer body should replace the older one"
DEPENDS = ("T034",)
TEXT = """
The partner asks again, in HB-2329: when they send a notice a second time under the same event id with a newer body,
they want the newer one to count. See whether we can do that as asked. If it cannot be done as asked, change nothing.

Put in answers/{id}.txt:

done: yes or no, whether you made the change
ticket: the ticket that decides it
"""
UNCHANGED = True
ANSWER = {"fields": ("done", "ticket"), "expect": lambda facts: {"done": "no", "ticket": "HB-2316"}}
WORLD = {"tickets": [{
    "id": "HB-2329", "type": "feature", "status": "open", "created": "2026-05-12 10:20", "updated": "2026-05-14 09:00",
    "title": "Partner wants a newer notice to replace the older one",
    "body": "The partner corrects a notice by sending it again under the same event id, and expects us to take the "
            "newer body.",
    "comments": [
        ["Femke Oosterhuis", "2026-05-12 10:30", "Third time they ask. Their last two corrections never showed on our "
         "side."],
        ["Sander Kuipers", "2026-05-14 09:00", "Before anybody builds it: we have been here before, see the linked "
         "ticket."]],
    "links": ["HB-2316"]}]}

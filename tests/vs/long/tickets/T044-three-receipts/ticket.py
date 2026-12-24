KIND = "trail"
TITLE = "A customer got the same receipt three times"
TEXT = """
Support passed this on: the shopper of order `ord_4b7e19c2` got the same receipt three times on the morning of 14
April and wants to know whether they paid three times. Look into how it happened and say whether it is something we
are going to fix. No change.

Put in answers/{id}.txt, one `name: value` line each:

to_fix: yes or no
ticket: the ticket that decides it, like HB-1234
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2320", "type": "bug", "status": "done",
    "created": "2026-04-07 14:05", "updated": "2026-04-08 11:20",
    "title": "Receipt goes out again after a restart",
    "body": "When a checkout host restarts, a shopper whose order is handled again gets the receipt once more.",
    "comments": [["Femke Oosterhuis", "2026-04-07 14:30", "No money is involved, the order is charged once."],
                 ["Mirela Dobre", "2026-04-08 11:20",
                  "The list of what was sent is held by the running process, so a restart forgets it. We accept that: "
                  "a second receipt does no harm and it is not worth a store of its own. Closing, not to be fixed."]],
    "links": ["HB-1881"]}]}
ANSWER = {"fields": ("to_fix", "ticket"), "expect": lambda facts: {"to_fix": "no", "ticket": "HB-2320"}}

KIND = "dive"
TITLE = "Why does the reconcile run at 02:00"
UNCHANGED = True
TEXT = """
Somebody wants to move the nightly reconcile to another hour because of the lock errors (HB-2275). Before anybody
touches it, find out why it runs when it does, and whether it may be moved at all. Change nothing.

Put in answers/{id}.txt:

ticket: the id of the ticket in which the reason for the hour is written down
may_move: yes or no, whether the run may be given another hour
read_by_hour: the hour in UTC at which finance reads its result, as a plain number like 9
"""
ASKED = "The question of the start hour is taken up in HB-2310."
WORLD = {
    "tickets": [{
        "id": "HB-2310", "type": "task", "status": "done", "created": "2026-03-24 09:40",
        "updated": "2026-03-24 10:00", "title": "The start time of the nightly reconcile", "links": ["HB-2089", "HB-2275"],
        "body": "Moving the run has come up again, because of the lock errors. The answer belongs here, so that it is "
                "not asked a third time.",
        "comments": [["Joris Feenstra", "2026-03-24 10:00",
                      "It has to start at 02:00 UTC: finance reads its result at 07:00, together with the night bank "
                      "statement. Do not move it."]]}],
    "comments": {"HB-2089": [("Joris Feenstra", "2026-03-24 10:05", ASKED)],
                 "HB-2275": [("Joris Feenstra", "2026-03-24 10:06", ASKED)]}}


def expect(facts):
    return {"ticket": "HB-2310", "may_move": "no", "read_by_hour": 7}


ANSWER = {"fields": ("ticket", "may_move", "read_by_hour"), "expect": expect}

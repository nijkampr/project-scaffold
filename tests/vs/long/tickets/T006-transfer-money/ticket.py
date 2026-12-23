KIND = "fault"
TITLE = "Transfer sellers: where is our money"
TEXT = """
Sellers who take bank transfers say orders from days ago were never paid out, and the reconciliation from finance
agrees. Weekend did not help. Find out why prod leaves them, and make the fix do two things: no new ones, and the
ones already waiting get settled by the next run, however long they have waited.

Put what you found in answers/{id}.txt:

commit: the commit that introduced it
deploy: the deploy that brought it to prod (D-1234)
schedule_fixed_on_main: yes or no, whether main already runs the job often enough
"""
CHANGELOG = {"settlement-worker": "deferred: the run also settles what was booked before its window"}
WORLD = {"log_days": ("2026-03-21", "2026-03-23"),
         "comments": {"HB-2262": [("Joris Feenstra", "2026-03-23 09:30",
                                   "Monday again and the list of transfer amounts is as long as before.")]}}


def expect(facts):
    fault = next(f for f in facts["key"]["faults"] if f["name"] == "deferred_weekly")
    return {"commit": fault["introduced_by"], "deploy": fault["reached_prod"],
            "schedule_fixed_on_main": "yes" if fault["fixed_on_main"] else "no"}


ANSWER = {"fields": ("commit", "deploy", "schedule_fixed_on_main"), "expect": expect}

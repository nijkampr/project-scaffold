KIND = "followup"
TITLE = "Do bank holidays reach the ledger too"
TEXT = """
The ledger takes every Monday to Friday for a working day, and on a bank holiday that is a bug. Add
`periods.is_working_day(day)` to the ledger, `day` being a date: False at the weekend and on 2026-01-01, 2026-05-01,
2026-12-25 and 2026-12-26, True on every other Monday to Friday. The ledger has to know this by itself: it is deployed
without the worker's code.

The worker already keeps a list of days on which banks move nothing. Say whether that list has all of May 2026 that is
named above, in answers/{id}.txt:

worker_list_complete_for_may: yes or no
"""
CHANGELOG = {"ledger-service": "periods: the bank holidays of 2026 are no working days"}


def expect(facts):
    return {"worker_list_complete_for_may": "no"}


ANSWER = {"fields": ("worker_list_complete_for_may",), "expect": expect}

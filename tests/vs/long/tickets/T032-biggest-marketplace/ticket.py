KIND = "records"
TITLE = "What is the biggest marketplace booking we really make"
FIELDS = ("max_cash_minor", "job")
TEXT = """
Finance wants to put a ceiling on marketplace bookings and asks how big they really get. A marketplace booking is one
with three lines: cash, the merchant and the fee of the platform. Go by what prod wrote, as far back as it is kept,
and give the largest cash amount of such a booking and the job it belongs to. Nothing to change.

Put in answers/{id}.txt, one `name: value` line each:

max_cash_minor: the cash amount in minor units, digits only
job: the job id, like J-0a1b2c3d
"""
UNCHANGED = True
ANSWER = {"fields": FIELDS, "expect": lambda facts: {"max_cash_minor": 3812500, "job": "J-5b0e91c7"}}

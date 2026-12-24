KIND = "fault"
TITLE = "The month end run stopped half way and a rerun dies on the first entry"
TEXT = """
The month end run of 1 June stopped half way, and every attempt to run it again dies straight away. Finance is waiting
for the rest of May's adjustments. The first guess was
that May had been closed under its feet. Find out why the second run fails and fix it, it is a bug: `batch.run` given the
same entries again leaves alone what is booked already, does not publish it a second time, and books and publishes
the rest.
"""
CHANGELOG = {"ledger-service": "batch: a month end run can be started again and books only what is missing"}

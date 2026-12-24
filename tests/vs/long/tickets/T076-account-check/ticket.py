KIND = "build"
TITLE = "Refuse a booking with an unknown or ownerless account"
DEPENDS = ("T073",)
TEXT = """
A booking on a mistyped account is stored today and only turns up in a sum that is off. `book.write` should run
`accounts.check` on every line before it stores anything: a line on an unknown group, or on a merchant or reserve
account without an owner, raises its ValueError and nothing of the booking is kept.

People on duty also need to look up the chart of accounts. Add `python3 -m ledger_service.chart`, with
`main(argv=None, conn=None, out=sys.stdout)` returning the exit status. `chart GROUP` prints `group side` for that
group, side being debit or credit, like `tax credit`. `chart` alone prints such a line for every group, sorted by
group.
"""
CHANGELOG = {"ledger-service": "book: a line on an unknown or ownerless account is refused; chart prints the groups"}

KIND = "build"
TITLE = "The entries of one job"
TEXT = """
When a merchant disputes a payment, whoever is on duty needs every line booked for that one job, and today that means
going into the store by hand.

Add `statements.of_job(conn, job)` in the ledger. It returns a list of `(entry_id, account, amount_minor)`, the
entries in the order they were booked and the lines of one entry by account name.

Add a command for it, `python3 -m ledger_service.lookup JOB`, in a new module `ledger_service/lookup.py` with
`main(argv=None, conn=None, out=sys.stdout)` returning the exit status. It prints one `entry_id;account;amount_minor`
line per booked line, in the same order. A job the ledger has nothing booked for is unknown to it.
"""
CHANGELOG = {"ledger-service": "lookup: every line booked for one job"}

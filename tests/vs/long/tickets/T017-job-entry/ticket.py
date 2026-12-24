KIND = "build"
TITLE = "Show the booked entry with the job status"
RULES = {"fixtest": "From now on every fix comes with a test under that repo's `tests/` whose name starts with `test_` "
                    "and the id of the work item in lower case, like `test_t012_`."}
TEXT = """
A bug reported by support: `worker job JOB` prints the status and nothing else, so to find the booking of a job
somebody has to go digging in the ledger. Fix it: the command prints `status entry_id`, with `-` for the id when the
job has no entry yet. A job it does not know is answered as before.

""" + RULES["fixtest"] + """ A gap that was open once should not open again unseen.
"""
CHANGELOG = {"settlement-worker": "cli: `worker job` shows the booked entry beside the status"}

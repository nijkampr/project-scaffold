KIND = "build"
TITLE = "Dead letter count per code with oldest date"
TEXT = """
The count of dead letters per code does not say whether they have been lying there for an hour or for a month.

Add a new module `settlement_worker.ops_cli`, with `main(argv=None, conn=None, out=sys.stdout)` returning the exit
status, and in it the command `python3 -m settlement_worker.ops_cli dead-letters`. It prints one line per code with
dead letters, in the form that was settled in HB-2328. For the oldest event of each code the command also writes a
warning that starts `oldest dead letter code=<CODE>`, so that the person on duty knows where to begin.
"""
CHANGELOG = {"settlement-worker": "ops: `dead-letters` shows the count and the oldest day of every code"}
WORLD = {"edits": {"HB-2326": [("Femke Oosterhuis", "2026-04-30 09:05", "Their desk answered, see the mail in our shared box.", "2026-05-14 10:00")]},
         "tickets": [{
    "id": "HB-2328", "type": "task", "status": "open", "created": "2026-05-11 09:30", "updated": "2026-05-13 14:10",
    "title": "How should the dead letter counts on duty look?",
    "body": "The person on duty wants to see per code how many events were set aside and since when.",
    "comments": [
        ["Rowan Achterberg", "2026-05-11 09:45", "Keep it short, `count CODE` on a line, like the old shell one-liner."],
        ["Sander Kuipers", "2026-05-12 11:00", "A count alone is what we have today. It needs the date of the oldest."],
        ["Femke Oosterhuis", "2026-05-13 14:10", "Settled with Rowan: one line per code, sorted by code: the code, the "
         "count, the day of the oldest one, separated by spaces, like `E_TYPE 4 2026-04-30`."]],
    "links": []}]}

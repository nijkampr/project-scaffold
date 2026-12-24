KIND = "fault"
TITLE = "The nightly reconcile says zero gaps but finance found two"
DEPENDS = ("T029",)
TEXT = """
The reconcile has reported `gaps=0` every night this week, and finance found two bookings that do not add up (HB-2262).
That is a bug.

It should compare both ways: a settled job needs its entry in the ledger, and every entry in the ledger needs a job
that got it settled. `reconcile.run(conn, ledger_entries)` returns what is missing its other half: first the ids of
the jobs, sorted, then the ids of the entries, sorted. Its finish line stays
`reconcile finished checked=<n> gaps=<m>`, `checked` being the number of settled jobs it compared and `gaps` the number
of ids returned. A reversed job, its entry and its `-r` mirror are no gap.
"""
CHANGELOG = {"settlement-worker": "reconcile: also reports ledger entries that no job was settled with"}
WORLD = {"comments": {"HB-2262": [("Joris Feenstra", "2026-05-14 09:20",
                                   "Two this week that the nightly run does not see. J-31d8a5c2 is settled and has no "
                                   "booking. J-6b0f92ed has a booking and was never settled. Both from Wednesday.")]}}

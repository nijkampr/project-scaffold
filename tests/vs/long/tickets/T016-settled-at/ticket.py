KIND = "build"
TITLE = "When was a job settled"
DEPENDS = ("T011",)
RULES = {"migrate": "From now on a change to what a store holds goes in as a numbered step in that repo's "
                    "`migrations.py`; a table definition that has shipped is not edited."}
TEXT = """
Finance wants to know when a job was settled. Give the jobs table of the worker a column `settled_at`: text, UTC in
the form 2026-03-20T10:00:00Z, NULL until the job is settled. `db.set_status(conn, job, status, entry_id=None, at=None)`
stores `at`, or the present time without one, when the status it sets is "settled". Another status leaves the column
as it is.

The worker has no list of migrations yet. Create `settlement_worker/migrations.py`, shaped like
`checkout_api/migrations.py`: `apply(conn, steps)`, which returns the names it applied, and `STEPS`, pairs of a name and
a script, the names like `w016_settled_at`. `db.connect` applies `STEPS`. The store file is opened again by every run
of the worker, so opening one a second time has to work.

""" + RULES["migrate"] + """ The queue hosts keep their store from one release to the next.
"""
CHANGELOG = {"settlement-worker": "db: a settled job says when it was settled (jobs.settled_at, a migration)"}

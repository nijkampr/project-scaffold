KIND = "build"
TITLE = "Cleanup dropped seen ids and an old event came back"
DEPENDS = ("T016",)
TEXT = """
The Sunday cleanup keeps the newest hundred thousand seen ids. In a busy week that is only a few days, and an old event
that was delivered again was taken for new. Keep ids by age instead.

In the worker, `db.mark_seen` also records the day in a new table `seen_at(event_id, day)`, `day` as `YYYY-MM-DD`.
`idempotency.trim(conn, keep_days=30, now=None)` removes the ids whose day lies more than `keep_days` days before `now`
(a `datetime.date`, today when not given) and returns how many ids it removed. An id without a day stays: we do not
know how old it is.
"""
CHANGELOG = {"settlement-worker": "idempotency: seen ids are kept thirty days, not by count"}

KIND = "build"
TITLE = "The reconcile hour has two places"
DEPENDS = ("T015",)
TEXT = """
In the worker, `config/base.json` has `reconcile.hour_utc` and `config/schedule.json` has an hour of its own for the
reconcile, and nobody can say which one counts. Make it one rule: add `scheduler.plan.hour_of(schedule, name,
settings)`, which returns the hour in UTC at which the job `name` runs. That is the `hour_utc` of its entry in the
schedule, unless the settings have `<name>.hour_utc`, which then wins.

This settles where the hour is read from. It is not a change of when anything runs, and wiring it into
`run_hour` is not part of this ticket.
"""
CHANGELOG = {"settlement-worker": "scheduler: one rule for the hour of a job, a setting wins over the schedule"}

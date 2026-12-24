KIND = "build"
TITLE = "Follow a payment through the worker"
RULES = {"logline": "From now on every line a service writes about a payment carries `job=<id>`, and no such line "
                    "carries a shopper's name or address."}
TEXT = """
On-call cannot follow a payment through the worker: at the level prod runs on, two steps say nothing.

- `deferred.add` writes its line at DEBUG. Make it an INFO line: `settlement deferred job=<id>`.
- `db.park` writes nothing. Make it write an INFO line `event parked code=<code> job=<id>`, with `-` for the id when
  the event has none.

`refund.reverse` already says what it did; leave it at that.

""" + RULES["logline"] + """ The on-call rota reads these lines, and more people can see them than should see who
bought what.
"""
CHANGELOG = {"settlement-worker": "deferred, db: a deferral and a parked event show up at INFO"}

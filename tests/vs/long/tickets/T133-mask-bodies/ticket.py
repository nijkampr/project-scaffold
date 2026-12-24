KIND = "build"
TITLE = "Dead letter bodies show shopper names"
DEPENDS = ("T016",)
TEXT = """
Somebody opened a set aside event in a meeting and there was a shopper's name and street on the big screen. The
bodies the worker stores must not show those.

Add `db.mask(body)` to the worker: it takes a body as text and returns it with the value of every key called `name`,
`shopper`, `street` or `address`, at whatever depth, replaced by the string `***`. Every other key and value stays. A
body that is not JSON cannot be picked apart, so for that it returns just the text `***`.

`db.park` stores the masked body. The rows that are there already need the same: `db.mask_existing(conn)` does that,
and `db.connect` runs it.
"""
CHANGELOG = {"settlement-worker": "db: names and addresses are masked in set aside event bodies, the stored ones too"}

KIND = "build"
TITLE = "A merchant we blocked by hand got paid"
DEPENDS = ("T024",)
TEXT = """
We blocked a merchant by hand, with no date, and they were paid anyway. The wait for new merchants had put its own hold
on the same job: it took the place of ours, and when its date came the money went out. That is a bug, fix it.

`holds.place` must not replace a hold that a person placed by hand and that has no date with another hold. Everything
else is replaced as before, a hand placed hold with a date included. A released hold, its reason starting with
`released:`, no longer counts as standing, so a new hold takes its place.
"""
CHANGELOG = {"settlement-worker": "holds: a hold placed by hand without a date is no longer replaced by another one"}

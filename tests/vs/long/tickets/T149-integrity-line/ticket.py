KIND = "build"
TITLE = "Integrity summary mentions every check"
TEXT = """
The integrity summary leaves out a check that found nothing, so nobody can tell from it whether that check ran.
`integrity.summary(found)` gives every check of `found` as `name count`, those with zero too, sorted by name and
separated by a comma and a space. When all of them are zero it stays `nothing`.
"""
CHANGELOG = {"ledger-service": "integrity: the summary names every check, those that found nothing too"}

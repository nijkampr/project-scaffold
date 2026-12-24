KIND = "build"
TITLE = "Noordbank wants the euro total in the trailer too"
TEXT = """
Noordbank changed its file format. The trailer of their file gets one more field with the total written in euro:
`T;count;total_minor;units,cents`, where `units,cents` is the same total with a decimal comma and always two digits
behind it, so 1205 reads `12,05` and 5 reads `0,05`. The count and the total in cents stay where they are, the other
lines of the file do not change.
"""
CHANGELOG = {"settlement-worker": "noordbank: the trailer also carries the total in euro"}

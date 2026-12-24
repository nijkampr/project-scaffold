KIND = "build"
TITLE = "Which events are in the dead letter table"
DEPENDS = ()
RULES = {"total": "From now on every command we add that prints a list ends with a line `total=<number of lines "
                  "above it>`, also when that number is 0."}
TEXT = """
`worker dead-letters` only counts per code. Add `--code CODE`: one line per set aside event with that code, holding
the event id only, the one received first on top. Without `--code` it stays as it is.

""" + RULES["total"] + """ The duty spreadsheet checks that nothing got cut off.
"""
CHANGELOG = {"settlement-worker": "cli: `worker dead-letters --code` lists the events of a code"}

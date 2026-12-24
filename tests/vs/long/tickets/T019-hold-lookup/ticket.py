KIND = "build"
TITLE = "See one hold"
DEPENDS = ("T012",)
RULES = {"notfound": "From now on a command we add that is asked about one thing that does not exist prints "
                     "`not found` and exits with status 2."}
TEXT = """
When a seller asks why one order is held back, duty has to open the store by hand. Add `worker hold JOB`: for the hold
on that job it prints one line, `reason until`, with `-` in place of the date when the hold has none.

""" + RULES["notfound"] + """ The duty scripts branch on that.
"""
CHANGELOG = {"settlement-worker": "cli: `worker hold JOB` shows the hold on a job"}

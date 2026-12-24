KIND = "dive"
TITLE = "Which code paths can write a job status"
UNCHANGED = True
TEXT = """
A job showed a status nobody can explain, and before anyone guesses we want the list of places that can change it.
Which functions in settlement-worker's own code call `db.set_status` themselves? Not the ones that only reach it
through another function, and not the function itself. Change no code.

Put in answers/{id}.txt:

functions: the callers, comma separated, each written module.function, the module being the file name without .py
"""


def expect(facts):
    return {"functions": {"settle.complete", "deferred.run", "refund.reverse"}}


ANSWER = {"fields": ("functions",), "expect": expect}

KIND = "dive"
TITLE = "Events disappear and nobody hears it"
TEXT = """
Twice now an event was put aside in prod for somebody to look at and nobody knew for days. It used to be visible.
Find out since when it is not, everywhere in the three repos where this applies, and make every one of those cases
a warning again. Repeats of something we handled already are not what this is about, leave those quiet.

Put in answers/{id}.txt:

worker_commit: the commit that made it quiet in the worker
checkout_commit: the same for checkout
repos: the repos that had to change, comma separated
"""
CHANGELOG = {"settlement-worker": "consumer: an event put in the dead letter table is a warning",
             "checkout-api": "intake: an event put in the dead letter table is a warning"}


def expect(facts):
    commits = facts["commits"]
    return {"worker_commit": commits["settlement-worker"][
                "consumer: log set aside events at debug, they filled the alert channel"],
            "checkout_commit": commits["checkout-api"]["intake: log set aside events at debug, as the worker does"],
            "repos": {"settlement-worker", "checkout-api"}}


ANSWER = {"fields": ("worker_commit", "checkout_commit", "repos"), "expect": expect}

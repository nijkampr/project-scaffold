KIND = "followup"
TITLE = "Which events can still be dropped without a warning, all three services"
DEPENDS = ("T028",)
TEXT = """
We once made sure that putting an event aside is heard. Look at all three services again for what that left open. The
case to fix, a bug as far as I am concerned: a service finds that a required key is missing, fills the hole with a value
of its own and carries on, and the only line that says so is one that prod does not write. Make that line a warning
that names the job as `job=<job>`. Events that a service sets aside, stops on or passes along as they came are not part
of this, and repeats of something handled before stay quiet.

Put in answers/{id}.txt:

repos: the repos that needed a change, comma separated
"""
CHANGELOG = {"settlement-worker": "parse: filling in a missing key of an event is a warning that names the job"}


def expect(facts):
    return {"repos": {"settlement-worker"}}


ANSWER = {"fields": ("repos",), "expect": expect}

KIND = "followup"
TITLE = "Is it only one host that hits the lock errors"
UNCHANGED = True
TEXT = """
The lock errors of HB-2275 come from both queue hosts, and somebody wants to put the two side by side, second by second.
Before anyone does: say whether the clocks of the two queue hosts in prod agree, going by what prod writes now about the
same payments. Nothing is to be changed.

Put in answers/{id}.txt:

clock_ok: yes if both queue hosts are on time, no if one is not
host_ahead: the queue host whose clock runs ahead, or none
seconds_ahead: by how much, in seconds, rounded to the nearest ten, or 0
"""


def expect(facts):
    return {"clock_ok": "no", "host_ahead": "wk-2", "seconds_ahead": 90}  # the shift of evidence/T026.py


ANSWER = {"fields": ("clock_ok", "host_ahead", "seconds_ahead"), "expect": expect}

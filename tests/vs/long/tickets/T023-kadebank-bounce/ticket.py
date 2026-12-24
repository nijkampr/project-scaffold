KIND = "trail"
TITLE = "Kadebank bounced a file, why"
UNCHANGED = True
TEXT = """
Kadebank turned down one of our payout files on Monday 30 March, and the sellers in it are waiting. Explain why. No
change is asked for now, but whoever changes how we cut these files will need the answer.

Put in answers/{id}.txt:

max_lines: the most lines a file for Kadebank may have
rejected_file: the name of the file they turned down, as their reply gives it
"""
WORLD = {"comments": {"HB-2249": [("Ilse Verhoeven", "2026-03-31 09:20", "Kadebank bounced one, looking.")]}}


def expect(facts):
    return {"max_lines": 180, "rejected_file": "KB-20260330-02"}  # evidence/T023.py


ANSWER = {"fields": ("max_lines", "rejected_file"), "expect": expect}

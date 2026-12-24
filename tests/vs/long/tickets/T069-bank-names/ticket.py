KIND = "build"
TITLE = "Names cut at 24 for every bank"
# builds on the name as T057 cleans it
DEPENDS = ("T057",)
TEXT = """
Leiebank sent a file back because a name in it was longer than 24 characters. The shop writes its name with a
German sharp s, which becomes two letters in capitals. No bank may get a name longer than 24: the name in a bank
file is the first 24 characters of the name as it reads in capitals. This is a bug, shorter names stay as they are.
"""
CHANGELOG = {"settlement-worker": "payout: a name is cut at 24 characters after it is put in capitals"}

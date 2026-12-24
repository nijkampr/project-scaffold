KIND = "build"
TITLE = "Skip bank files on closed days, including May"
TEXT = """
A bug the banks just told us about: we send them payout files on days they do not move money, and those files bounce.
Two things are wrong. Our calendar lacks three closed days: 14 May 2026, 25 May 2026 and 31 December 2026. And
`bankfile.write_all` does not look at the calendar at all. On a run date that is not a banking day it must write
nothing (the sink is not called) and return 0. On a banking day it works as it does now.
"""
CHANGELOG = {"settlement-worker": "bankfile: no files on a day the banks are closed; three more closed days"}

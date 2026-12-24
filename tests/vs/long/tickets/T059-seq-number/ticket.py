KIND = "build"
TITLE = "Leiebank wants a sequence number per file"
TEXT = """
A fix for Leiebank: when a run is cut into more than one file, they reject the second as a repeat of the first, the
two headers being the same. Their header becomes `DATE=<run date>|SEQ=<n>`. `bankfile.build(bank, run_date,
payouts, sequence=1)` takes the number, and `bankfile.write_all` numbers the files of one call 1, 2 and so on.
Writing the same run again gives the same numbers. The headers of the other banks do not change.
"""
CHANGELOG = {"settlement-worker": "leiebank: the header carries the number of the file within its run"}

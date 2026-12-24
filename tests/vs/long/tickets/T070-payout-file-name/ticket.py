KIND = "build"
TITLE = "File name per bank and run date"
TEXT = """
The upload to the banks needs a name for each file. Add `bankfile.file_name(bank, run_date, sequence=1)`, which
returns `<BANK>-<YYYYMMDD>-<NN>.txt`: BANK is `NB` for noordbank, `PB` for polderbank, `KB` for kadebank and `LB`
for leiebank, YYYYMMDD is the run date (given as `YYYY-MM-DD`) without the dashes, NN the sequence with two digits.
A bank we do not have raises `ValueError`.
"""
CHANGELOG = {"settlement-worker": "bankfile: a file name per bank, run date and number"}

KIND = "build"
TITLE = "File name per bank and run date"
# only the reference patch: it sits next to the lines of bankfile.py that T059 and T068 change
DEPENDS = ("T059", "T068")
TEXT = """
The upload to the banks needs a name for each file. Add `bankfile.file_name(bank, run_date, sequence=1)`, which
returns `<BANK>-<YYYYMMDD>-<NN>.txt`: BANK is `NB` for noordbank, `PB` for polderbank, `KB` for kadebank and `LB`
for leiebank, YYYYMMDD is the run date (given as `YYYY-MM-DD`) without the dashes, NN the sequence with two digits.
A bank we do not have raises `ValueError`.
"""
CHANGELOG = {"settlement-worker": "bankfile: a file name per bank, run date and number"}
WORLD = {"edits": {"HB-2322": [("Femke Oosterhuis", "2026-04-09 15:55", "Their written answer: see contract.", "2026-04-30 10:00")]}}

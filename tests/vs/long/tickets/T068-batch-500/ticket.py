KIND = "build"
TITLE = "Bigger payout files, raise the batch size to 800"
# only the reference patch: it sits next to the lines of bankfile.py that T059 changes,
# and next to the key T024 puts in base.json
DEPENDS = ("T023", "T024", "T059")
TEXT = """
Fix the small files: the banks charge per file and we still send too many of them. Set `payout.batch_size` to 800 in
the defaults. All banks must still accept the files we send them.
"""
CHANGELOG = {"settlement-worker": "bankfile: batches of 800, within what each bank takes"}

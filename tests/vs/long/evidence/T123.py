"""Main of the ledger carries the next version number before anything is tagged with it.

A release writes VERSION itself and leaves the source the edits work on at the first commit's text, so that is the old
text here."""
COMMITS = [
    ("ledger-service", "2026-03-18T18:00", "Mirela Dobre", "version: main is 3.10.0 from here on",
     [("VERSION", "0.1.0\n", "3.10.0\n")]),
]

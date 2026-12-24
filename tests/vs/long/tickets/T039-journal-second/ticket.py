KIND = "followup"
TITLE = "Does the bookkeeper journal also round or lose cents"
TEXT = """
After the tax return finance asks the same about the other two exports. The CSV export is fine. The TOTAL of the
bookkeeper journal counts only the positive lines, and that is how the bookkeeper wants it.

What the journal does let through is an entry whose lines do not add up to zero, which booking would refuse. Make
`bookkeeping.journal(entries, date)` raise `ValueError("unbalanced <entry_id>")` for such an entry, with the id of
that entry. The file it writes for good entries stays exactly as it is.
"""
CHANGELOG = {"ledger-service": "export: the journal refuses an entry that does not add up to zero"}

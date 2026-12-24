KIND = "build"
TITLE = "List the settled jobs the books do not know"
DEPENDS = ("T019",)
TEXT = """
Before the books of a month are closed finance goes through the settled jobs that have no booking behind them. Add
`worker gaps ENTRY_ID [ENTRY_ID ...]`, given the entry ids the ledger has: it prints the id of each settled job whose
entry is not among them, one per line, sorted.
"""
CHANGELOG = {"settlement-worker": "cli: `worker gaps` lists the settled jobs without a known booking"}

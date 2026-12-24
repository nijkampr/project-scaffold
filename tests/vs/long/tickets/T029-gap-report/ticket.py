KIND = "build"
TITLE = "List the settled jobs the books do not know"
DEPENDS = ("T019",)
TEXT = """
Before the books of a month are closed finance goes through the settled jobs that have no booking behind them. Add
`worker gaps ENTRY_ID [ENTRY_ID ...]`, given the entry ids the ledger has: it prints the id of each settled job whose
entry is not among them, one per line, sorted. What finance wrote in HB-2314 about the list applies too.
"""
CHANGELOG = {"settlement-worker": "cli: `worker gaps` lists the settled jobs without a known booking"}
WORLD = {"tickets": [{
    "id": "HB-2314", "type": "task", "status": "open", "created": "2026-04-02 09:30", "updated": "2026-04-02 14:10",
    "title": "A list of settled jobs without a booking", "links": [],
    "body": "Finance wants to see which settled jobs the books do not know, to go through them by hand.",
    "comments": [
        ["Femke Oosterhuis", "2026-04-02 11:05", "Last month we found some of these from a seller's complaint."],
        ["Joris Feenstra", "2026-04-02 14:10", "One thing for whoever builds it: a reversed job has no matching entry "
         "on purpose. Reversed jobs are not gaps, ever."]]}]}

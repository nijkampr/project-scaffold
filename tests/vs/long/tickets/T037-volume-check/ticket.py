KIND = "records"
TITLE = "Month figures look high for some shops"
TEXT = """
Sales put the month figures per shop next to what the merchants report, and some are far too high. Their guess is
that some of the shop ids in the prod checkout lines are our own test shops. Which are? Nothing to change.

Put in answers/{id}.txt, one `name: value` line:

test_shops: the ids of our own shops, comma separated
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2318", "type": "task", "status": "done",
    "created": "2026-04-01 16:10", "updated": "2026-04-02 09:40",
    "title": "Keep our own shops in prod apart",
    "body": "We place orders in prod from shops of our own to try things with real money paths. Nobody outside the "
            "team knows which they are, and sales is about to count them.",
    "comments": [["Tomas Brandsma", "2026-04-02 09:40",
                  "Ours are `maple-lab`, `cedar-sandbox` and `copper-demo`. Leave these three out of every money "
                  "report."]],
    "links": []}]}
ANSWER = {"fields": ("test_shops",),
          "expect": lambda facts: {"test_shops": {"maple-lab", "cedar-sandbox", "copper-demo"}}}

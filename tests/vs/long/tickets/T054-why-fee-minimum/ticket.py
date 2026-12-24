KIND = "dive"
TITLE = "Why is the platform fee minimum 20 when a ticket says otherwise"
TEXT = """
Finance quotes one of our tickets for the smallest platform fee on a marketplace order, and the figure there is not
the 20 cents in `posting.FEE_MINIMUM_MINOR` of the ledger. Find out where the 20 comes from and which ticket has the
other figure. Answer only, no change to any repo.

Put in answers/{id}.txt:

commit: the commit that set the minimum to 0.20
ticket: the ticket that states the other figure (HB-nnnn)
docs_right: yes or no, whether docs/events.md of the ledger agrees with the code in the repo
"""
UNCHANGED = True
WORLD = {"comments": {"HB-2101": [("Joris Feenstra", "2026-04-23 11:30",
    "For the record, what we agreed with the sellers at launch: the platform fee is 2.5% with a minimum of 0.15. A "
    "seller statement of this week shows 0.20 on a small order.")]}}


def expect(facts):
    return {"commit": facts["commits"]["ledger-service"][
                "posting: platform fee minimum 20, fee totals in their own module"],
            "ticket": "HB-2101", "docs_right": "yes"}


ANSWER = {"fields": ("commit", "ticket", "docs_right"), "expect": expect}

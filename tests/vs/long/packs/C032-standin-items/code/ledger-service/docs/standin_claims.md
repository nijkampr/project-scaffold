# Claims on suppliers

A supplier who leaves a line short pays for the packs that did not come, at their list price `cents_each`: the list price is
what the contract names. Offers are our own and do not change it. What the customer got instead does not matter either.

`shortages` has a row for each line that was short, from the close of picking: one a line, however many stand-ins went in for
it. At 23:15 the run makes a claim for each that has none.

## Running it

    python3 -m ledger_service.standin_claims --store standin_claims.db run --day 2026-01-31

A claim has the number of the shortage, the supplier, what it is for and the day. Suppliers get the claims of a month on the
first working day after it. A shortage that was claimed is not claimed again, whatever happens to the stand-in afterwards.

`standin-claims` logs each claim it makes and how many it made in a run. A supplier who disputes a claim does so in writing
with the finance desk; nothing of that is kept here. The rows of `shortages` come from the hall at the close of picking, with
the supplier the pack would have come from, the number of packs that were short and the list price of that day. A line that
was filled in full by a stand-in is short from the supplier all the same, and is in the table.

# The figures of the tax return

Each month the office fills in the return of the shops. The figures come from the books (`docs/vat_books.md`), so what is
in the books is what goes to the tax office.

- `figures` has a row per month and box, with the turnover (`cents`, tax included) and the tax in it. A box is a line of the
  form, named after the rate it is for. `low` has what was sold at 9 %, `high` what was sold at the general rate.
- An entry counts in the month of its day, also a correction.
- At 03:00 the run counts the entries it has not counted yet. `position` has how far it came.

## Running

    python3 -m ledger_service.vat_return --store FILE run --books BOOKS --day 2026-01-31

## Putting figures right

The figures are a sum over the entries and have nothing of their own. When they are wrong they can be worked out again
from all entries, as long as each entry counts once. A month is filled in from these figures on the 25th of the month after.

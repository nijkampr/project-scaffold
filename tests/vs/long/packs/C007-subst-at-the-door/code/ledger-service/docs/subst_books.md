# Shortage accounts of the suppliers

A supplier who leaves us short pays a fee for each pack that was not there, whatever the customer got instead.

- `shortages` is what the pickers could not fill, taken over as it comes in. The store keeps three weeks.
- The fee is `fee_cents` in `config/subst_books.json`, unless the host has a setting of its own (`deploys show subst-books
  prod`).
- At 23:30 the run books the shortages, one entry each in `entries`.
- When the fault was ours and not the supplier's, finance waives the shortage: a row in `waived`, and it is never booked.
- On Monday at 07:00 every supplier gets a statement of the week before, Monday to Sunday, and the money moves.

## Putting an account right

- An entry of a week that has its statement stays as it is, the supplier has it on paper. So does the statement.
- What is missing is booked in the week that is open now.
- An entry that is too high or too low in the open week can be changed in place.
- A shortage has one entry. A waived one has none.

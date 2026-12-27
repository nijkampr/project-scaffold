# Charges for a change of address

Every zone has a charge (`cents_per_zone` in `config/swap_charges.json`). A customer pays it when he orders (`paid_cents`
of the order). When the order gets another address, he pays or gets back the difference.

- He pays the zone charge of the address he asked for last, among his changes that came in before the list of the hall that has the order was
  made, wherever the van went in the end. A delivery that went astray is made good by the desk.
- At 02:30 the run books the difference in `charges`: above zero it is taken from his account, below zero paid back. What he
  has paid for the order is `paid_cents`, plus its charges, less its write-offs, less what is in `by_hand`.
- A row in `by_hand` is money the desk gave back from the till. It counts as paid back.
- On Monday at 06:00 the open rows go to the bank (`sent`).
- A debit the bank sent back was never paid. Collections asks for it again, from what `charges` and `write_offs` say.

## Putting a charge right

A charge is never removed. An `open` one may be changed in place, or be followed by a further row. A `sent` one never
changes: the difference is a new row (`corrects` may name the first). When a debit that came back asked too much, nothing is
paid back for it, as nothing came in: the part that was not owed goes in `write_offs`, with the charge. The hall of a row is
the hall the order was placed with. The books take new rows and write-offs by themselves; a row that changes after they took
it needs its entry put right as well.

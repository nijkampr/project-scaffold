# The books of the deliveries

Settlement sends a message for every charge and every credit (`docs/fee_debits.md` there), and at 02:00 the books take in
what came. `source` is the charge or the credit a message is about. The feed now and then sends a message twice; it has
its own `msg` then and the same `source`.

- `entries`: a charge is income, a credit takes it away.
- The books follow what settlement did. A wrong charge is put right in settlement, and its credit reaches the books by
  itself. Nothing is typed in here by hand.

## Putting an entry right

An entry is never changed or taken out. A message that was not booked and should have been is booked by a script from
`messages`, with an entry of its own, dated the day it is put right.

## Looking something up

`messages` is the feed as it came, and is kept. `taken` has what the night has dealt with, whether or not it made an entry
of it. The log of `fee-books` names every entry, and every message that was passed over, with its `source` and its order.

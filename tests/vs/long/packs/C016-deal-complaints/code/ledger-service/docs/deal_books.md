# Deal books

A shop pays for the money the deals take off its orders. The checkout tells the books, and the books put it on the account.

- `incoming` has the messages of the checkout. A message has all that the order has off at that moment, and `rev` counts the
  messages of one order. They can arrive in another order than they were sent.
- `entries` is the account of the shops: below zero is what a shop pays. What the account has for an order is what its last
  message says, the one with the highest `rev`.
- At 03:10 the run books what came in on the days before.
- On Monday at 07:00 each shop gets the statement of the week before.
- What a customer gets back from us later, and what a code takes off, is not the shop's.

## Putting an entry right

- An entry is never changed or taken out, not of an open week either. It is put right by a further entry for the difference,
  with the first entry of the order in `corrects`, dated the day it is made.
- A statement that was sent stays. The further entry is on the next one.

## In the log

The job is `deal-books`. `message taken` is what came in from the checkout, with the order, its `rev` and all it has off.
`entry booked` is what the run put on an account. `statement sent` is one statement, and `statements closed` says for how
many shops.

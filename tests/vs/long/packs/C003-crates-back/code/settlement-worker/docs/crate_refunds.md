# Crate refunds

A customer who brings a crate back to a pickup point gets the deposit back.

- `deposits` is what the checkout charged, taken over each hour. An order of the old shop system (`W-004711`) has no amount
  there: that system did not pass it on. It charged 2.50 for a big crate and 1.50 for a small one, always.
- The points send the crates on to an intake hall. Each scan there is a row in `returns`, with the state `ok` or `damaged`.
  A customer who brings half of his crates today and the rest next week has two returns.
- At 02:30 the run makes a refund for each return of the days before that has none. A damaged crate gets nothing.
- On Tuesday and Thursday at 06:00 the open refunds go to the bank.

## Putting a refund right

- A refund that is `open` is changed in place.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too little, the
  customer gets another refund for the same return, with the difference as its amount and the first one in `corrects`. When
  it was too much we don't ask it back: the difference is a row in `write_offs`.
- A return in `by_hand` was paid by support from the till, in full. It is settled and gets no refund.
- A refund is always above zero.

The books of the shops take over new refunds and write-offs by themselves in the night after, each of them once. When an
`open` refund changes after that night, nothing tells the books, so its entry there has to be put right as well: the two
agree on what a refund is.

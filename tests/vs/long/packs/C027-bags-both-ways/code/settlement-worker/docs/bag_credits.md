# Bag credits

A customer who hands a cool bag to the driver gets its money back, 1.00 a bag (`cents_per_bag` in
`config/bag_credits.json`, and it is what the checkout charges).

- `had` is each delivery with cool bags, as the driver handed them over, with all the bags of the order.
- `handins` is what the checkout took down at the doors, with the `msg` of the handheld. `done` says the run has seen it.
- At 02:35 the run makes a credit for each hand-in of the days before that it has not seen.
- On Monday and Thursday at 06:00 the open credits go to the bank: `paid`.

## Putting a credit right

- A credit is never taken out of the store. One that is `open` is changed in place, or `dropped` when nothing is owed.
- One that was `paid` is what the customer has on his account, so its row never changes. When it was too little, the
  customer gets another credit for the same hand-in, with the difference as its amount and the first one in `corrects`. When
  it was too much we don't ask it back: the difference is a row in `write_offs`.
- A credit is always above zero.
- A hand-in that does not count (a row in `voids` of the checkout) gets nothing, and is `done`.
- A command that runs in production has the stores and the repo and no log lines.

# What the carriers are paid

A carrier is paid for each round one of its vans drove: an amount for each stop it rang at and an amount for each
kilometre. A ring where nobody opened is a stop like any other, and so is the second try on another day.

- `rounds` and `visits` are taken over from the plans and the checkout each hour. `vans` says whose van is which.
- At the end of a round the device sends the kilometres, a row in `readings` with `source` `van`. When the van is moved at
  the yard it sends once more, a little higher. The first reading is the round.
- At 02:30 the run makes a line in `lines` for each round of the days before that has a reading and no line. The stops of
  a line are the labels the round rang at, each once.
- On Tuesday at 06:00 the open lines go to the bank, one transfer a carrier.
- `stop_cents` and `km_cents` are in `config/route_pay.json`, unless the host has a setting of its own (`deploys show
  route-pay prod`). A new rate for a kilometre is `km_cents_new`, from the day of `km_new_from`. It is the day the round
  was driven that counts, not the day the line was made.
- A new line reaches the books of the shops (`docs/route_costs.md` in the ledger) in the night after, once.

## Putting a line right

- What a round is owed is kept in the store: the visits have to say which round rang where, and the readings how far it
  drove. Change the visit here as well when it is changed in the checkout.
- A line that is `open` may be changed in place.
- One that was `sent` stays as it is. The difference is a line of its own for the same round, with the first one in
  `corrects`. It may be below zero: it is taken off the next transfer.
- What support paid by hand is in `by_hand`. It counts as paid, for that round.
- The books of the shops take new lines by themselves in the night after. When an `open` line changes after that night,
  nothing tells the books, so they have to be put right as well: the two agree on what a line is.

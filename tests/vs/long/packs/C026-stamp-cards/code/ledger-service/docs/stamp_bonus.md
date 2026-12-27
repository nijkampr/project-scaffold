# The interest of the stamp cards

A full card is worth 0.50 more than was paid for it. The shop that sold the first stamp of the card pays that. It is charged the
way the stamps are booked (`stamp_books`): a statement a week, sent and never changed.

- At 03:20 the run books each card that filled up and has no entry yet, with the `day` it filled up. `incoming` is filled by
  the feed of the checkout.
- On Monday at 07:00 each shop gets a bonus statement. Every entry says in `statement` which it is on.
- An entry that should have been on a statement and was on none goes on a statement of its own, sent at once.

## The tables

The store is `stamp_bonus.db`. `entries` has one row for each card that was charged, with the shop, the cents and the day the
card filled up. `statements` is the same shape as in the books of the stamps. Ids of entries start with `SX-`. The log lines
of the job are under `stamp-bonus`.

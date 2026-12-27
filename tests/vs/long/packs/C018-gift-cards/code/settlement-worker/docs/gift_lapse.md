# Cards that run out

A card does not last for ever. It is good for a year after its money was paid.

- At 23:20 the run takes each card that was sold 365 days ago or longer and still has something on it, and writes a row in
  `lapses` with what was left. It reads the accounts of the cards and writes only its own store.
- The night of the cards posts a lapse as a `lapse` move (`docs/gift_pay.md` in checkout-api), with its id in `ref`.
- A card lapses once. A row is never removed.

## Undoing a lapse

A lapse that should not have been is set to `undone` in `lapses`: finance counts each one that is `done` as money of ours.
The money goes back with a `correction` move on the card, with the id of the lapse in `ref`. The desk does that by hand now
and then, and then the card has its money but the row may still say `done`. Nobody gets the same money back twice.

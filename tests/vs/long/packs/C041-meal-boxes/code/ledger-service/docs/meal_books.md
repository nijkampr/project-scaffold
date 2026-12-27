# Meal boxes: supplier accounts

One account per supplier. An entry is what we owe him: above zero for goods that went into boxes, below zero for what is
taken back of that.

- `incoming` is what came over the feed: a row of the supplier shares (`share`, `withdrawn` for what was not in the box
  after all, `correction` when a share was put right).
- At 03:00 the job books each row of `incoming` that has no entry, once.
- On Monday at 07:00 each supplier gets the statement of the week before. A week that has been sent is closed.

## Putting an entry right

A row that is money and was never booked gets its entry from `book --day` with today, in the week that is open.
An entry is never changed or removed. What was wrong gets a new entry of the kind `correction`, dated in the week that is
still open, with the difference as its amount and the entry it corrects in `corrects`. A correction that the shares made
comes over the feed and is booked by the job like any other row: it is not booked a second time by hand.

# Settling weighed goods

The checkout charged an estimate. Once the goods are weighed, the customer pays what was in the bag at the price of the
line, and this module charges or gives back the difference.

- `lines`, `estimates` and `readings` are taken over each hour from the checkout and the picking.
- At 02:00 the run makes a settlement for each line that was weighed on the days before and has none: the grams of all
  its readings, and the difference in cents. Below zero goes back to the customer.
- We never charge more than a tenth of the estimate on top, however heavy the bag (`over_permille`). What is less comes
  back in full.
- On Monday and Wednesday at 06:00 the open settlements go to the bank and are `done` from then on.
- The books of the shops take new settlements over by themselves in the night after, each of them once. When an `open`
  settlement changes after that night, nothing tells the books, so its entry there has to be put right as well: the two
  agree on what a settlement is.

## Putting a settlement right

- One that is `open` is changed in place: its grams and its cents.
- One that is `done` is what the customer saw on his account, so its row never changes. When he paid too much, he gets
  the difference back: a new settlement for the same line, `open`, with the first one in `corrects`. When he paid too
  little we do not ask him again: the difference is a row in `write_offs`.
- A line that was never settled gets its settlement now, whichever way it goes. The run does that by itself.
- A line in `by_hand` was paid back by support from the till. It is closed and gets no settlement.
- The `readings` here are a copy. Putting one right in the picking does not change this one: what was put right there is
  put right here as well, in the same way.

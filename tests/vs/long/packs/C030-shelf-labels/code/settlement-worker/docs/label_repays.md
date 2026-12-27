# Money back for a price on the shelf

A customer who paid more for a line than the shelf of that shop said for the same pieces or grams, at the moment of the
sale, gets the difference back on the card he paid with. It does not matter why the two were not the same. When the lane
took less than the shelf said, nothing is asked back.

- What the shelf said is what the price tag showed at that moment (`docs/label_batches.md`). A multi-buy tag says: each
  full group of pieces at the group price, the pieces beyond at the price of one. A price for a kilo goes by the weight,
  half a cent up.
- `repays` has the money that goes back by the bank, one or more rows for a line. On Tuesday and Thursday at 06:00 the
  open rows go to the bank.
- `desk` has what the service desk of a shop paid back in cash. Those lines are settled, as far as the amount goes.
- Whoever gives money back writes it on the line in the store of the lanes as well (`docs/label_till.md`).

## Putting a repayment right

- A row that is `open` is changed in place, or gets a second row with the rest and the first one in `corrects`.
- A row that was `sent` is what the customer has, so it never changes. The rest is another row with it in `corrects`.
- A row is always above zero.

## A row of `repays`

`line`, `shop` and `payer` are those of the sale. `state` is `open` until the transfer takes the row, then `sent`, with
the day in `sent_on`. `made_on` is the day the row was written. A transfer takes every open row there is, so a row that
is written after it waits for the next one.
